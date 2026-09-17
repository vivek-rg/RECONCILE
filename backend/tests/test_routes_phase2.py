"""API route tests for Phase 2."""

import pytest
from httpx import AsyncClient
from app.db.session import SessionLocal
from app.models.supplier import Supplier


@pytest.mark.asyncio
async def test_api_list_events(async_client: AsyncClient):
    """Test GET /api/v1/events."""
    response = await async_client.get("/api/v1/events")
    assert response.status_code == 200
    events = response.json()
    assert isinstance(events, list)


@pytest.mark.asyncio
async def test_api_feed_endpoint(async_client: AsyncClient):
    """Test POST /api/v1/events/feed."""
    response = await async_client.post("/api/v1/events/feed")
    assert response.status_code == 200
    events = response.json()
    assert len(events) >= 2
    for ev in events:
        assert ev["data_provenance"] == "real"


@pytest.mark.asyncio
async def test_api_webhook_endpoint(async_client: AsyncClient):
    """Test POST /api/v1/events/webhook."""
    db = SessionLocal()
    supp = db.query(Supplier).first()
    db.close()

    payload = {
        "event_type": "price_shock",
        "supplier_id": supp.id,
        "price_change_pct": 15.0,
        "severity": "medium",
        "source": "api_test"
    }
    response = await async_client.post("/api/v1/events/webhook", json=payload)
    assert response.status_code == 200
    event = response.json()
    assert event["type"] == "price_shock"
    assert event["severity"] == "medium"
