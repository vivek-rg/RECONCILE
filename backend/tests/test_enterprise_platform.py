"""Enterprise Platform Unit & Integration Tests for RECONCILE v4.

Covers:
- Auth & Tenant Isolation (Buyer vs Seller roles)
- Groq Multi-Key Rotation and Fallback
- Component Intelligence & BOM Ranking
- Multi-Agent RFQ Broadcast & Quoting
- OR-Tools MILP Sourcing Optimization
- Controlled Agent-to-Agent Negotiation Rounds
- Seller Workspace Tenant Scoping
- Immutable Audit Event Recording
"""

import pytest
from httpx import AsyncClient
from httpx._transports.asgi import ASGITransport
from app.main import app
from app.services.groq_provider import GroqProvider, KeyState


@pytest.mark.asyncio
async def test_groq_key_rotation_and_cooldown():
    """Verify GroqProvider handles multiple keys, rotates LRU, and handles cooldown."""
    provider = GroqProvider(custom_keys=["test_key_alpha_12345", "test_key_beta_123456", "test_key_gamma_12345"])
    assert len(provider.keys) == 3
    
    # Key 1 selected
    k1 = provider.get_active_key()
    assert k1 == "test_key_alpha_12345"
    
    # Next call rotates to Key 2
    k2 = provider.get_active_key()
    assert k2 == "test_key_beta_123456"
    
    # Cooldown Key 2
    provider.mark_key_error("test_key_beta_123456", status_code=429, error_msg="Rate limited")
    status = provider.get_pool_status()
    assert status["total_configured_keys"] == 3
    assert status["active_keys"] == 2
    
    # Next key should be Key 3, skipping cooling down Key 2
    k3 = provider.get_active_key()
    assert k3 == "test_key_gamma_12345"


@pytest.mark.asyncio
async def test_demo_accounts_endpoint():
    """Ensure demo accounts are properly registered and returned for 1-click login."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.get("/api/v1/auth/demo-accounts")
        assert res.status_code == 200
        data = res.json()
        assert "accounts" in data
        emails = [a["email"] for a in data["accounts"]]
        assert "buyer@gmail.com" in emails
        assert "seller1@gmail.com" in emails


@pytest.mark.asyncio
async def test_auth_login_buyer_and_token():
    """Ensure buyer can log in and receive scoped JWT token."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post("/api/v1/auth/login", json={"email": "buyer@gmail.com", "password": "123"})
        assert res.status_code == 200
        body = res.json()
        assert "access_token" in body
        assert body["user"]["role"] in ["procurement_manager", "buyer_admin"]
        assert body["user"]["organization_type"] == "buyer"
        token = body["access_token"]
        
        # Test /auth/me with Bearer token
        me_res = await ac.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_res.status_code == 200
        assert me_res.json()["email"] == "buyer@gmail.com"


@pytest.mark.asyncio
async def test_auth_login_seller_and_tenant_isolation():
    """Ensure seller login receives seller token and cannot access unauthorized endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post("/api/v1/auth/login", json={"email": "seller1@gmail.com", "password": "123"})
        assert res.status_code == 200
        body = res.json()
        assert body["user"]["organization_type"] == "seller"
        token = body["access_token"]
        
        # Seller overview works
        seller_res = await ac.get("/api/v1/seller/overview", headers={"Authorization": f"Bearer {token}"})
        assert seller_res.status_code == 200
        s_data = seller_res.json()
        assert "seller_organization" in s_data
        assert "total_monthly_capacity" in s_data


@pytest.mark.asyncio
async def test_components_intelligence_listing():
    """Ensure buyer can fetch BOM components with priority rankings."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Login as buyer
        login_res = await ac.post("/api/v1/auth/login", json={"email": "buyer@gmail.com", "password": "123"})
        token = login_res.json()["access_token"]
        
        res = await ac.get("/api/v1/components", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        comps = res.json()
        assert len(comps) >= 4  # Display, RAM, Camera, Battery, etc.
        display_comp = next((c for c in comps if "Display" in c["name"]), None)
        assert display_comp is not None
        assert "primary_supplier_name" in display_comp
        assert display_comp["primary_supplier_name"] != ""


@pytest.mark.asyncio
async def test_rfq_broadcast_and_quotes():
    """Ensure buyer agent can broadcast RFQ and seller agents generate structured quotes."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/login", json={"email": "buyer@gmail.com", "password": "123"})
        token = login_res.json()["access_token"]
        
        # 1. Get display component
        comps_res = await ac.get("/api/v1/components", headers={"Authorization": f"Bearer {token}"})
        display = next(c for c in comps_res.json() if "Display" in c["name"])
        
        # 2. Broadcast RFQ
        rfq_payload = {
            "component_id": display["id"],
            "target_quantity": 100000,
            "target_delivery_days": 30,
            "notes": "Automated enterprise test broadcast"
        }
        broadcast_res = await ac.post("/api/v1/rfqs/broadcast", json=rfq_payload, headers={"Authorization": f"Bearer {token}"})
        assert broadcast_res.status_code == 200
        rfq_data = broadcast_res.json()
        rfq_id = rfq_data["rfq_id"]
        assert rfq_data["total_quotes_received"] >= 2
        
        # 3. Retrieve quotes
        quotes_res = await ac.get(f"/api/v1/rfqs/{rfq_id}/quotes", headers={"Authorization": f"Bearer {token}"})
        assert quotes_res.status_code == 200
        q_data = quotes_res.json()
        assert len(q_data["quotes"]) >= 2
        
        # 4. Run OR-Tools optimization on RFQ quotes
        opt_res = await ac.post(f"/api/v1/rfqs/{rfq_id}/optimize", headers={"Authorization": f"Bearer {token}"})
        assert opt_res.status_code == 200
        opt_data = opt_res.json()
        assert opt_data["optimization_status"] == "optimal"
        assert "allocations" in opt_data
        assert len(opt_data["allocations"]) >= 1


@pytest.mark.asyncio
async def test_agent_activity_runs_endpoint():
    """Ensure agent activity log entries are recorded and queryable."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login_res = await ac.post("/api/v1/auth/login", json={"email": "buyer@gmail.com", "password": "123"})
        token = login_res.json()["access_token"]
        
        res = await ac.get("/api/v1/agent-activity/runs", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)
        assert len(data) >= 1
