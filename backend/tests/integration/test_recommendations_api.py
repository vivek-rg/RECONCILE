import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_recommendations_workflow_and_api(async_client: AsyncClient):
    # 1. Generate Recommendation via Autonomous Workflow
    gen_payload = {
        "scenario_type": "PRICE_SHOCK",
        "trigger_parameters": {
            "supplier_id": "SUP-001",
            "price_increase_percentage": 20.0,
            "product_ids": ["PROD-001"],
        },
        "title": "API Test Recommendation: Apex Global Price Shock",
    }
    
    response = await async_client.post("/api/v1/recommendations/generate", json=gen_payload)
    assert response.status_code == 201
    rec_data = response.json()
    
    assert rec_data["id"] is not None
    assert rec_data["title"] == "API Test Recommendation: Apex Global Price Shock"
    assert rec_data["scenario"] == "PRICE_SHOCK"
    assert "reasoning_explanation" in rec_data
    assert len(rec_data["alternatives"]) == 3
    
    rec_id = rec_data["id"]
    
    # 2. Get Detail
    detail_res = await async_client.get(f"/api/v1/recommendations/{rec_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == rec_id
    
    # 3. List recommendations
    list_res = await async_client.get("/api/v1/recommendations")
    assert list_res.status_code == 200
    all_recs = list_res.json()
    assert len(all_recs) >= 1
    assert any(r["id"] == rec_id for r in all_recs)
    
    # 4. Filter by scenario
    filter_res = await async_client.get("/api/v1/recommendations?scenario=PRICE_SHOCK")
    assert filter_res.status_code == 200
    filtered = filter_res.json()
    assert all(r["scenario"] == "PRICE_SHOCK" for r in filtered)
    
    # 5. Switch candidate alternative
    alt_b = next(a for a in rec_data["alternatives"] if "Maximum Cost Savings" in a["name"])
    switch_res = await async_client.post(
        f"/api/v1/recommendations/{rec_id}/select-alternative",
        json={"alternative_id": alt_b["id"]},
    )
    assert switch_res.status_code == 200
    updated = switch_res.json()
    assert updated["status"] == "UNDER_REVIEW"
    
    selected = [a for a in updated["alternatives"] if a["is_selected"]]
    assert len(selected) == 1
    assert selected[0]["id"] == alt_b["id"]
