"""API route tests for Phase 5: Messaging, Reply Parsing, and Contracts."""

import pytest
from httpx import AsyncClient
from app.db.session import SessionLocal
from app.models.supplier import Supplier
from app.models.recommendation import Recommendation


@pytest.mark.asyncio
async def test_api_messaging_rfq_draft(async_client: AsyncClient):
    """Test POST /api/v1/messaging/rfq/draft."""
    payload = {
        "supplier_name": "Lone Star Containers",
        "item_name": "Heavy-Duty Corrugated Boxes",
        "quantity": 2500.0,
        "required_lead_time_days": 5
    }
    response = await async_client.post("/api/v1/messaging/rfq/draft", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "message_text" in data
    assert data["word_count"] < 60


@pytest.mark.asyncio
async def test_api_messaging_reply_parse(async_client: AsyncClient):
    """Test POST /api/v1/messaging/reply/parse."""
    payload = {
        "reply_text": "We can do $19.20 per box delivered in 4 days. Net 30 payment."
    }
    response = await async_client.post("/api/v1/messaging/reply/parse", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["price_per_unit"] == 19.20
    assert data["lead_time_days"] == 4
    assert data["confidence"] >= 0.75


@pytest.mark.asyncio
async def test_api_contract_compliance_check(async_client: AsyncClient):
    """Test POST /api/v1/contracts/compliance-check."""
    db = SessionLocal()
    supp = db.query(Supplier).first()
    db.close()

    payload = {
        "supplier_id": supp.id,
        "allocated_quantity": 500.0
    }
    response = await async_client.post("/api/v1/contracts/compliance-check", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "is_compliant" in data
    assert "supplier_name" in data
