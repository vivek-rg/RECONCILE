"""Integration tests for Optimization REST APIs"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_api_solve_optimization(async_client: AsyncClient):
    payload = {
        "scenario_type": "GENERAL_OPTIMIZATION",
        "product_skus": ["MCU-32X-PRO", "CELL-21700-50E"],
        "planning_horizon_days": 30,
        "weights": {
            "cost_weight": 0.45,
            "risk_weight": 0.35,
            "lead_time_weight": 0.10,
            "reliability_weight": 0.10,
        },
        "constraints": {
            "max_supplier_allocation_pct": 65.0,
            "enforce_moq": True,
            "allow_backup_suppliers": True,
        },
    }
    response = await async_client.post("/api/v1/optimization/solve", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "run_id" in data
    assert data["status"] in ["OPTIMAL", "FEASIBLE"]
    assert "comparison" in data
    assert len(data["allocations"]) > 0


@pytest.mark.asyncio
async def test_api_compare_optimization_scenarios(async_client: AsyncClient):
    payload = {
        "scenario_type": "PRICE_SHOCK",
        "product_skus": ["MCU-32X-PRO"],
        "planning_horizon_days": 30,
        "constraints": {
            "price_overrides": {"SUP-001": {"MCU-32X-PRO": 22.00}},
            "max_supplier_allocation_pct": 60.0,
        },
    }
    response = await async_client.post("/api/v1/optimization/scenarios/compare", json=payload)
    assert response.status_code == 200
    comp = response.json()
    assert "current_strategy" in comp
    assert "optimized_strategy" in comp
    assert "cost_savings_usd" in comp
    assert "summary_verdict" in comp


@pytest.mark.asyncio
async def test_api_get_optimization_runs_and_detail(async_client: AsyncClient):
    # Solve one run first
    solve_res = await async_client.post(
        "/api/v1/optimization/solve",
        json={"scenario_type": "DISRUPTION", "product_skus": ["MCU-32X-PRO"], "planning_horizon_days": 30},
    )
    assert solve_res.status_code == 200
    run_id = solve_res.json()["run_id"]

    # List runs
    list_res = await async_client.get("/api/v1/optimization/runs")
    assert list_res.status_code == 200
    runs = list_res.json()
    assert len(runs) > 0

    # Get run detail
    detail_res = await async_client.get(f"/api/v1/optimization/runs/{run_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["run_id"] == run_id
    assert len(detail["allocations"]) > 0
