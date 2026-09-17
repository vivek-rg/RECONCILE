"""Unit tests for Impact Analysis Engine"""
import pytest
from app.core.database import AsyncSessionLocal
from app.engines.impact.impact_engine import impact_engine
from app.schemas.impact import (
    PriceShockAnalysisRequest,
    DisruptionAnalysisRequest,
    DemandSurgeImpactRequest,
    ConcentrationAnalysisRequest,
)


@pytest.mark.asyncio
async def test_price_shock_impact_analysis():
    async with AsyncSessionLocal() as session:
        req = PriceShockAnalysisRequest(
            supplier_code="SUP-001",
            price_increase_pct=15.0,
            duration_months=12,
        )
        result = await impact_engine.analyze_price_shock(session, req)
        assert result.trigger_event_type == "PRICE_SHOCK"
        assert result.projected_additional_cost > 0
        assert result.projected_cost_change_pct == 15.0
        assert result.affected_products_count > 0
        assert len(result.affected_products) > 0
        assert len(result.traceability_log) >= 3


@pytest.mark.asyncio
async def test_supplier_disruption_impact_analysis():
    async with AsyncSessionLocal() as session:
        req = DisruptionAnalysisRequest(
            supplier_code="SUP-001",
            capacity_drop_pct=100.0,
            duration_days=30,
        )
        result = await impact_engine.analyze_supplier_disruption(session, req)
        assert result.trigger_event_type == "SUPPLIER_DISRUPTION"
        assert result.service_level_impact_pct < 0
        assert result.projected_lead_time_delay_days > 0
        assert result.affected_products_count > 0
        assert len(result.traceability_log) >= 2


@pytest.mark.asyncio
async def test_demand_surge_impact_analysis():
    async with AsyncSessionLocal() as session:
        req = DemandSurgeImpactRequest(
            product_sku="MCU-32X-PRO",
            surge_pct=50.0,
            duration_days=30,
        )
        result = await impact_engine.analyze_demand_surge(session, req)
        assert result.trigger_event_type == "DEMAND_SURGE"
        assert result.projected_additional_cost > 0
        assert result.projected_cost_change_pct == 50.0


@pytest.mark.asyncio
async def test_concentration_impact_analysis():
    async with AsyncSessionLocal() as session:
        req = ConcentrationAnalysisRequest(
            supplier_code="SUP-001",
            max_target_allocation_pct=50.0,
        )
        result = await impact_engine.analyze_concentration(session, req)
        assert result.trigger_event_type == "SUPPLIER_CONCENTRATION"
        assert result.affected_products_count > 0
        assert len(result.summary_narrative) > 0
