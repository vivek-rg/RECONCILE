"""Integration tests for Demand and Inventory REST APIs"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_demand_history_api(async_client: AsyncClient):
    response = await async_client.get("/api/v1/demand/history/MCU-32X-PRO?days=30")
    assert response.status_code == 200
    points = response.json()
    assert len(points) == 30
    first = points[0]
    assert "date" in first
    assert "quantity_demanded" in first


@pytest.mark.asyncio
async def test_get_demand_forecast_api(async_client: AsyncClient):
    response = await async_client.get("/api/v1/demand/forecast/MCU-32X-PRO?horizon_days=30")
    assert response.status_code == 200
    data = response.json()
    assert data["product_sku"] == "MCU-32X-PRO"
    assert data["forecast_horizon_days"] == 30
    assert len(data["forecast_points"]) == 30
    assert "baseline_stats" in data
    assert data["total_projected_demand"] > 0


@pytest.mark.asyncio
async def test_post_demand_surge_simulation_api(async_client: AsyncClient):
    payload = {
        "product_sku": "MCU-32X-PRO",
        "surge_percentage": 75.0,
        "duration_days": 30,
    }
    response = await async_client.post("/api/v1/demand/surge-simulation", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["product_sku"] == "MCU-32X-PRO"
    assert data["surge_percentage"] == 75.0
    assert data["surged_daily_demand"] > data["baseline_daily_demand"]
    assert "accelerated_runout_days" in data
    assert "recommended_procurement_action" in data


@pytest.mark.asyncio
async def test_get_inventory_health_api(async_client: AsyncClient):
    response = await async_client.get("/api/v1/inventory/health")
    assert response.status_code == 200
    data = response.json()
    assert data["total_skus"] >= 50
    assert "average_days_of_supply" in data
    assert len(data["items"]) >= 50


@pytest.mark.asyncio
async def test_get_inventory_shortages_api(async_client: AsyncClient):
    response = await async_client.get("/api/v1/inventory/shortages")
    assert response.status_code == 200
    alerts = response.json()
    assert isinstance(alerts, list)
