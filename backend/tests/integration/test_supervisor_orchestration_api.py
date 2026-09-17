"""Integration tests for Multi-Agent Supervisor Orchestration across all 4 scenarios"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_orchestrate_scenario1_price_shock(async_client: AsyncClient):
    payload = {
        "scenario_type": "PRICE_SHOCK",
        "trigger_parameters": {"supplier_code": "SUP-001", "price_increase_pct": 15.0},
    }
    response = await async_client.post("/api/v1/agents/orchestrate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["scenario_type"] == "PRICE_SHOCK"
    assert len(data["agent_steps"]) == 6  # Data, Risk, Planning, Sourcing, Optimization, Reasoning
    assert "reasoning" in data
    assert "1. What Changed:" in data["reasoning"]["full_narrative"]
    assert data["optimization_result"]["cost_savings_usd"] is not None


@pytest.mark.asyncio
async def test_orchestrate_scenario2_disruption(async_client: AsyncClient):
    payload = {
        "scenario_type": "DISRUPTION",
        "trigger_parameters": {"supplier_code": "SUP-001", "capacity_drop_pct": 100.0, "duration_days": 30},
    }
    response = await async_client.post("/api/v1/agents/orchestrate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["scenario_type"] == "DISRUPTION"
    assert data["risk_assessment"]["severity"] in ["CRITICAL", "HIGH"]


@pytest.mark.asyncio
async def test_orchestrate_scenario3_demand_surge(async_client: AsyncClient):
    payload = {
        "scenario_type": "DEMAND_SURGE",
        "trigger_parameters": {"product_sku": "MCU-32X-PRO", "surge_pct": 50.0, "duration_days": 30},
    }
    response = await async_client.post("/api/v1/agents/orchestrate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["scenario_type"] == "DEMAND_SURGE"


@pytest.mark.asyncio
async def test_orchestrate_scenario4_concentration(async_client: AsyncClient):
    payload = {
        "scenario_type": "CONCENTRATION",
        "trigger_parameters": {"supplier_code": "SUP-001", "max_target_allocation_pct": 50.0},
    }
    response = await async_client.post("/api/v1/agents/orchestrate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["scenario_type"] == "CONCENTRATION"
