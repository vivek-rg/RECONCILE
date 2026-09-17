"""Integration tests for Impact Analysis REST APIs"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_api_price_shock_impact(async_client: AsyncClient):
    payload = {
        "supplier_code": "SUP-001",
        "price_increase_pct": 20.0,
        "duration_months": 12,
    }
    response = await async_client.post("/api/v1/impact/price-shock", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["trigger_event_type"] == "PRICE_SHOCK"
    assert data["projected_additional_cost"] > 0
    assert "analysis_id" in data
    assert len(data["affected_products"]) > 0


@pytest.mark.asyncio
async def test_api_disruption_impact(async_client: AsyncClient):
    payload = {
        "supplier_code": "SUP-001",
        "capacity_drop_pct": 75.0,
        "duration_days": 45,
    }
    response = await async_client.post("/api/v1/impact/disruption", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["trigger_event_type"] == "SUPPLIER_DISRUPTION"
    assert data["service_level_impact_pct"] < 0
    assert data["projected_lead_time_delay_days"] > 0


@pytest.mark.asyncio
async def test_api_demand_surge_impact(async_client: AsyncClient):
    payload = {
        "product_sku": "MCU-32X-PRO",
        "surge_pct": 40.0,
        "duration_days": 30,
    }
    response = await async_client.post("/api/v1/impact/demand-surge", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["trigger_event_type"] == "DEMAND_SURGE"
    assert data["projected_additional_cost"] > 0


@pytest.mark.asyncio
async def test_api_concentration_impact(async_client: AsyncClient):
    payload = {
        "supplier_code": "SUP-001",
        "max_target_allocation_pct": 50.0,
    }
    response = await async_client.post("/api/v1/impact/concentration", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["trigger_event_type"] == "SUPPLIER_CONCENTRATION"


@pytest.mark.asyncio
async def test_api_get_impact_history_and_detail(async_client: AsyncClient):
    # Trigger one analysis first
    post_res = await async_client.post(
        "/api/v1/impact/price-shock",
        json={"supplier_code": "SUP-002", "price_increase_pct": 10.0, "duration_months": 6},
    )
    assert post_res.status_code == 200
    analysis_id = post_res.json()["analysis_id"]

    # Test history list
    list_res = await async_client.get("/api/v1/impact/history")
    assert list_res.status_code == 200
    history = list_res.json()
    assert len(history) > 0

    # Test detail query
    detail_res = await async_client.get(f"/api/v1/impact/{analysis_id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["analysis_id"] == analysis_id
    assert len(detail["traceability_log"]) > 0
