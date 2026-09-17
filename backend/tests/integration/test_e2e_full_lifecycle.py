import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_e2e_scenario_1_price_shock_full_lifecycle(async_client: AsyncClient):
    """
    Scenario 1: Supplier Price Shock (25% price increase on SUP-001).
    Full lifecycle: Ingestion -> Risk Engine -> Agents -> OR-Tools -> Rec -> Policy -> Approval -> ERP Execution -> Outcome.
    """
    # 1. Health Check
    health_res = await async_client.get("/api/v1/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "online"

    # 2. Trigger Autonomous Recommendation
    gen_res = await async_client.post(
        "/api/v1/recommendations/generate",
        json={
            "scenario_type": "PRICE_SHOCK",
            "trigger_parameters": {
                "supplier_id": "SUP-001",
                "price_increase_percentage": 25.0,
                "product_ids": ["PROD-001"],
            },
            "title": "E2E Test: 25% Price Shock on Apex Semiconductor",
        },
    )
    assert gen_res.status_code == 201
    rec = gen_res.json()
    rec_id = rec["id"]
    assert rec["scenario"] == "PRICE_SHOCK"
    assert rec["estimated_savings"] > 0
    assert len(rec["alternatives"]) == 3

    # 3. Policy Evaluation
    eval_res = await async_client.post(f"/api/v1/policies/evaluate/{rec_id}")
    assert eval_res.status_code == 200
    eval_summary = eval_res.json()
    assert eval_summary["total_policies_checked"] >= 5

    # 4. Human Approval with Executive Override
    app_res = await async_client.post(
        f"/api/v1/approvals/{rec_id}/approve",
        json={
            "reviewer_name": "Executive VP of Global Procurement",
            "comments": "Approved price shock mitigation reallocation.",
            "overrides": [
                {
                    "policy_code": "POL-SPEND-LIMIT",
                    "justification": "Approved under strategic contingency reallocation budget.",
                }
            ],
        },
    )
    assert app_res.status_code == 200
    assert app_res.json()["new_status"] == "APPROVED"

    # 5. Simulated Downstream ERP & WMS Execution
    exec_res = await async_client.post(
        f"/api/v1/executions/execute/{rec_id}",
        json={
            "execution_connector": "Simulated Enterprise Gateway (SAP S/4HANA & Blue Yonder)",
            "operator_id": "Procurement Automation Lead",
            "auto_sync_inventory": True,
            "generate_rfqs": True,
        },
    )
    assert exec_res.status_code == 201
    exec_data = exec_res.json()
    assert exec_data["status"] == "COMPLETED"
    assert len(exec_data["items"]) >= 4

    # 6. Realized Outcome Recording
    outcome_res = await async_client.post(
        "/api/v1/audit/outcomes",
        json={
            "recommendation_id": rec_id,
            "execution_id": exec_data["id"],
            "actual_savings": rec["estimated_savings"] * 0.98,
            "actual_risk_score": 27.0,
            "actual_service_level": 98.5,
            "actual_otif_pct": 99.0,
            "cycle_time_hours": 0.8,
            "notes": "Month-end audit: Price shock fully mitigated with 98% predicted savings realized.",
        },
    )
    assert outcome_res.status_code == 201
    assert outcome_res.json()["recommendation_id"] == rec_id

    # 7. Timeline Verification
    timeline_res = await async_client.get(f"/api/v1/audit/timeline/RECOMMENDATION/{rec_id}")
    assert timeline_res.status_code == 200
    timeline = timeline_res.json()
    assert timeline["total_events"] >= 2
    assert any(e["action"] == "RECOMMENDATION_GENERATED" for e in timeline["events"])
    assert any(e["action"] == "APPROVAL_DECIDED" for e in timeline["events"])


@pytest.mark.asyncio
async def test_e2e_scenario_2_disruption_full_lifecycle(async_client: AsyncClient):
    """
    Scenario 2: Supplier Disruption (30-day typhoon outage on SUP-001).
    Full lifecycle: Disruption Blast Radius -> Secondary Supplier Capacity -> TMS Expedited Logistics -> Execution.
    """
    # 1. Generate Disruption Mitigation
    gen_res = await async_client.post(
        "/api/v1/recommendations/generate",
        json={
            "scenario_type": "DISRUPTION",
            "trigger_parameters": {
                "disrupted_supplier_id": "SUP-001",
                "expected_duration_days": 30,
            },
            "title": "E2E Test: 30-Day Disruption Continuity Plan",
        },
    )
    assert gen_res.status_code == 201
    rec = gen_res.json()
    rec_id = rec["id"]

    # 2. Select Resilience Alternative (Strategy C)
    strat_c = next(a for a in rec["alternatives"] if "Resilience" in a["name"])
    switch_res = await async_client.post(
        f"/api/v1/recommendations/{rec_id}/select-alternative",
        json={"alternative_id": strat_c["id"]},
    )
    assert switch_res.status_code == 200
    assert switch_res.json()["status"] == "UNDER_REVIEW"

    # 3. Approve
    app_res = await async_client.post(
        f"/api/v1/approvals/{rec_id}/approve",
        json={
            "reviewer_name": "Operations Director",
            "comments": "Approved rapid resilience reroute.",
        },
    )
    assert app_res.status_code == 200

    # 4. Execute
    exec_res = await async_client.post(
        f"/api/v1/executions/execute/{rec_id}",
        json={
            "execution_connector": "Simulated Enterprise Gateway (Manhattan TMS)",
            "operator_id": "Logistics Dispatcher",
            "auto_sync_inventory": True,
            "generate_rfqs": True,
        },
    )
    assert exec_res.status_code == 201
    assert exec_res.json()["status"] == "COMPLETED"


@pytest.mark.asyncio
async def test_e2e_scenario_3_demand_surge_full_lifecycle(async_client: AsyncClient):
    """
    Scenario 3: Demand Surge (+45% volume surge).
    Full lifecycle: Surge Forecast -> Inventory ROP calculation -> Multi-Supplier Volume Split.
    """
    gen_res = await async_client.post(
        "/api/v1/recommendations/generate",
        json={
            "scenario_type": "DEMAND_SURGE",
            "trigger_parameters": {
                "surge_percentage": 45.0,
                "duration_days": 30,
            },
            "title": "E2E Test: +45% Demand Surge Capacity Expansion",
        },
    )
    assert gen_res.status_code == 201
    rec_id = gen_res.json()["id"]

    # Approve & Execute
    await async_client.post(
        f"/api/v1/approvals/{rec_id}/approve",
        json={"reviewer_name": "Demand Planning VP", "comments": "Approved surge buffer allocation."},
    )

    exec_res = await async_client.post(
        f"/api/v1/executions/execute/{rec_id}",
        json={"operator_id": "Planning Orchestrator"},
    )
    assert exec_res.status_code == 201
    assert exec_res.json()["status"] == "COMPLETED"


@pytest.mark.asyncio
async def test_e2e_scenario_4_concentration_full_lifecycle(async_client: AsyncClient):
    """
    Scenario 4: Supplier Concentration (Single-source risk de-risking under <=65% cap).
    Full lifecycle: Concentration detection -> Multi-sourcing allocation -> Policy Compliance.
    """
    gen_res = await async_client.post(
        "/api/v1/recommendations/generate",
        json={
            "scenario_type": "CONCENTRATION",
            "trigger_parameters": {
                "supplier_id": "SUP-001",
                "max_allowed_share_pct": 65.0,
            },
            "title": "E2E Test: Single-Source Concentration De-risking",
        },
    )
    assert gen_res.status_code == 201
    rec_id = gen_res.json()["id"]

    # Policy Evaluation Check
    eval_res = await async_client.post(f"/api/v1/policies/evaluate/{rec_id}")
    assert eval_res.status_code == 200
    assert eval_res.json()["overall_status"] in ["COMPLIANT", "REQUIRES_APPROVAL", "AUTO_ELIGIBLE"]

    # Approve & Execute
    await async_client.post(
        f"/api/v1/approvals/{rec_id}/approve",
        json={"reviewer_name": "Chief Risk Officer", "comments": "Approved diversification mandate."},
    )

    exec_res = await async_client.post(
        f"/api/v1/executions/execute/{rec_id}",
        json={"operator_id": "Enterprise Risk Lead"},
    )
    assert exec_res.status_code == 201
    assert exec_res.json()["status"] == "COMPLETED"
