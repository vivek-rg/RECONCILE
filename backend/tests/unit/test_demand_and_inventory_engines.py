"""Unit tests for Demand Forecasting, Inventory Engine, and Surge Simulation"""
import pytest
from datetime import date, timedelta
from app.core.database import AsyncSessionLocal
from app.engines.demand.forecasting import HoltLinearForecaster
from app.engines.demand.inventory_engine import InventoryEngine, inventory_engine
from app.engines.demand.surge_simulator import DemandSurgeSimulator, demand_surge_simulator
from app.schemas.demand import DemandSurgeSimulationRequest


def test_holt_linear_forecasting():
    forecaster = HoltLinearForecaster()
    today = date.today()
    # 30 days of baseline historical demand with slight upward trend
    history = [(today - timedelta(days=30 - i), 100 + i * 2) for i in range(30)]

    stats = forecaster.calculate_demand_stats("TEST-SKU", "Test Product", history)
    assert stats.historical_days_analyzed == 30
    assert stats.daily_average_demand > 100
    assert stats.coefficient_of_variation >= 0

    forecasts = forecaster.fit_predict(history, horizon_days=14)
    assert len(forecasts) == 14
    for fp in forecasts:
        assert fp.forecasted_quantity > 0
        assert fp.confidence_lower_bound <= fp.forecasted_quantity
        assert fp.confidence_upper_bound >= fp.forecasted_quantity


def test_statistical_safety_stock_and_rop():
    # Mean demand = 50 units/day, std = 10, lead time = 14 days
    ss = InventoryEngine.calculate_statistical_safety_stock(
        mean_daily_demand=50.0,
        std_daily_demand=10.0,
        lead_time_days=14,
        lead_time_std_dev=1.5,
        service_level_z=1.645,
    )
    assert ss > 0
    assert ss >= 100  # Statistical buffer

    rop = InventoryEngine.calculate_reorder_point(
        mean_daily_demand=50.0,
        lead_time_days=14,
        safety_stock=ss,
    )
    # DDLT = 50 * 14 = 700 + ss
    assert rop == 700 + ss


@pytest.mark.asyncio
async def test_inventory_engine_health_scan():
    async with AsyncSessionLocal() as session:
        summary = await inventory_engine.get_inventory_health_summary(session)
        assert summary.total_skus >= 50
        assert summary.average_days_of_supply > 0
        assert summary.total_inventory_value_usd > 0
        assert len(summary.items) >= 50


@pytest.mark.asyncio
async def test_demand_surge_simulation():
    async with AsyncSessionLocal() as session:
        req = DemandSurgeSimulationRequest(
            product_sku="MCU-32X-PRO",
            surge_percentage=50.0,
            duration_days=30,
        )
        response = await demand_surge_simulator.simulate_surge(session, req)
        assert response.product_sku == "MCU-32X-PRO"
        assert response.surge_percentage == 50.0
        assert response.surged_daily_demand > response.baseline_daily_demand
        assert response.accelerated_runout_days < response.original_runout_days
        assert len(response.recommended_procurement_action) > 0
