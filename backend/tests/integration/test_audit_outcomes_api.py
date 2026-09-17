import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_audit_outcomes_and_feedback_api(async_client: AsyncClient):
    # 1. Query Audit Logs
    logs_res = await async_client.get("/api/v1/audit/logs?limit=10")
    assert logs_res.status_code == 200
    logs = logs_res.json()
    assert isinstance(logs, list)
    assert len(logs) >= 1

    # 2. Generate a recommendation
    gen_res = await async_client.post(
        "/api/v1/recommendations/generate",
        json={
            "scenario_type": "PRICE_SHOCK",
            "trigger_parameters": {
                "supplier_id": "SUP-001",
                "price_increase_percentage": 18.0,
                "product_ids": ["PROD-001"],
            },
            "title": "Audit & Outcomes API Test Recommendation",
        },
    )
    assert gen_res.status_code == 201
    rec_id = gen_res.json()["id"]

    # 3. Retrieve Entity Timeline
    timeline_res = await async_client.get(f"/api/v1/audit/timeline/RECOMMENDATION/{rec_id}")
    assert timeline_res.status_code == 200
    timeline = timeline_res.json()
    assert timeline["entity_id"] == rec_id
    assert timeline["total_events"] >= 1

    # 4. Record Realized Outcome
    outcome_res = await async_client.post(
        "/api/v1/audit/outcomes",
        json={
            "recommendation_id": rec_id,
            "actual_savings": 22500.0,
            "actual_risk_score": 28.5,
            "actual_service_level": 98.0,
            "actual_otif_pct": 99.1,
            "cycle_time_hours": 1.2,
            "notes": "Verified against month-end financial ledger.",
        },
    )
    assert outcome_res.status_code == 201
    outcome_data = outcome_res.json()
    assert outcome_data["recommendation_id"] == rec_id
    assert outcome_data["actual_savings"] == 22500.0

    # 5. Get Analytics
    analytics_res = await async_client.get("/api/v1/audit/outcomes/analytics")
    assert analytics_res.status_code == 200
    analytics = analytics_res.json()
    assert analytics["total_outcomes_tracked"] >= 1
    assert any(o["id"] == outcome_data["id"] for o in analytics["outcomes"])
    assert isinstance(analytics["cumulative_actual_savings_usd"], float)

    # 6. Submit Stakeholder Feedback
    feedback_res = await async_client.post(
        "/api/v1/audit/feedback",
        json={
            "recommendation_id": rec_id,
            "rating": 5,
            "feedback_text": "Autonomous execution saved 3 days of manual procurement analysis.",
            "recommended_model_adjustment": "Consider adding weekend delivery penalty factors.",
        },
    )
    assert feedback_res.status_code == 201
    feedback_data = feedback_res.json()
    assert feedback_data["rating"] == 5

    # 7. List Feedback
    list_fb_res = await async_client.get("/api/v1/audit/feedback")
    assert list_fb_res.status_code == 200
    all_fb = list_fb_res.json()
    assert len(all_fb) >= 1
    assert any(f["id"] == feedback_data["id"] for f in all_fb)
