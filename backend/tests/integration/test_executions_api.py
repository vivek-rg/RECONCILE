import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_executions_api_workflow(async_client: AsyncClient):
    # 1. Generate recommendation
    gen_res = await async_client.post(
        "/api/v1/recommendations/generate",
        json={
            "scenario_type": "DISRUPTION",
            "trigger_parameters": {
                "disrupted_supplier_id": "SUP-001",
                "expected_duration_days": 30,
            },
            "title": "Disruption Scenario API Execution Test",
        },
    )
    assert gen_res.status_code == 201
    rec_id = gen_res.json()["id"]

    # 2. Approve Recommendation
    app_res = await async_client.post(
        f"/api/v1/approvals/{rec_id}/approve",
        json={
            "reviewer_name": "Integration Test Director",
            "comments": "Approved for testing automated execution API.",
        },
    )
    assert app_res.status_code == 200

    # 3. Trigger Simulated Execution
    exec_res = await async_client.post(
        f"/api/v1/executions/execute/{rec_id}",
        json={
            "execution_connector": "Simulated Enterprise Gateway (SAP S/4HANA & Blue Yonder)",
            "operator_id": "Integration Tester",
            "auto_sync_inventory": True,
            "generate_rfqs": True,
        },
    )
    assert exec_res.status_code == 201
    exec_data = exec_res.json()

    assert exec_data["id"] is not None
    assert exec_data["recommendation_id"] == rec_id
    assert exec_data["status"] == "COMPLETED"
    assert len(exec_data["items"]) >= 4

    exec_id = exec_data["id"]

    # 4. Get Execution Detail
    detail_res = await async_client.get(f"/api/v1/executions/{exec_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == exec_id
    assert detail_res.json()["status"] == "COMPLETED"

    # 5. List Executions
    list_res = await async_client.get("/api/v1/executions")
    assert list_res.status_code == 200
    execs = list_res.json()
    assert len(execs) >= 1
    assert any(e["id"] == exec_id for e in execs)
