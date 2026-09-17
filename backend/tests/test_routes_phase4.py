"""API route tests for Phase 4: Recommendations and Multi-Agent Pipeline."""

import pytest
from httpx import AsyncClient
from app.db.session import SessionLocal
from app.models.supplier import Supplier
from app.models.disruption_event import DisruptionEvent


@pytest.mark.asyncio
async def test_api_trigger_recommendation_pipeline(async_client: AsyncClient):
    """Test POST /api/v1/recommendations/pipeline."""
    db = SessionLocal()
    houston_supp = db.query(Supplier).filter(Supplier.location == "Houston, TX").first()
    event = DisruptionEvent(
        type="disruption",
        severity="critical",
        source="api_test",
        location_lat=houston_supp.lat,
        location_lng=houston_supp.lng,
        radius_km=100.0,
        data_provenance="synthetic"
    )
    db.add(event)
    db.commit()
    event_id = event.id
    db.close()

    payload = {"event_id": event_id}
    response = await async_client.post("/api/v1/recommendations/pipeline", json=payload)
    assert response.status_code == 200
    rec = response.json()
    assert rec["disruption_event_id"] == event_id
    assert rec["status"] == "pending_review"
    assert "allocations" in rec["action_json"]
    assert "explanation_text" in rec


@pytest.mark.asyncio
async def test_api_list_and_get_recommendation(async_client: AsyncClient):
    """Test GET /api/v1/recommendations and GET /api/v1/recommendations/{id}."""
    list_res = await async_client.get("/api/v1/recommendations")
    assert list_res.status_code == 200
    recs = list_res.json()
    assert len(recs) >= 1

    first_id = recs[0]["id"]
    detail_res = await async_client.get(f"/api/v1/recommendations/{first_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["id"] == first_id
    assert "score_breakdown_json" in detail
