"""Unit tests for Risk and Opportunity Engines"""
import pytest
from app.core.database import AsyncSessionLocal
from app.engines.risk.risk_engine import RiskEngine, risk_engine
from app.engines.opportunity.opportunity_engine import OpportunityEngine, opportunity_engine
from app.models.risk import RiskSeverity


def test_risk_composite_formula():
    # 50% probability, 60 impact: (0.35 * 50) + (0.65 * 60) = 17.5 + 39.0 = 56.5
    score = RiskEngine.calculate_composite_score(0.50, 60.0)
    assert score == 56.5
    assert RiskEngine.determine_severity(score) == RiskSeverity.HIGH

    # Critical boundary
    crit_score = RiskEngine.calculate_composite_score(0.95, 80.0)
    assert crit_score >= 75.0
    assert RiskEngine.determine_severity(crit_score) == RiskSeverity.CRITICAL

    # Low boundary
    low_score = RiskEngine.calculate_composite_score(0.10, 20.0)
    assert low_score < 25.0
    assert RiskEngine.determine_severity(low_score) == RiskSeverity.LOW


@pytest.mark.asyncio
async def test_risk_engine_scan():
    async with AsyncSessionLocal() as session:
        result = await risk_engine.scan_and_evaluate_risks(session)
        assert result.status == "SUCCESS"
        assert result.risks_detected > 0
        assert result.network_risk_score > 0

        summary = await risk_engine.get_risk_summary(session)
        assert summary.total_active_risks > 0
        assert len(summary.categories_breakdown) > 0


@pytest.mark.asyncio
async def test_opportunity_engine_scan():
    async with AsyncSessionLocal() as session:
        result = await opportunity_engine.scan_and_identify_opportunities(session)
        assert result.status == "SUCCESS"
        assert result.opportunities_found > 0
        assert result.total_potential_savings_usd > 0

        summary = await opportunity_engine.get_opportunity_summary(session)
        assert summary.total_opportunities > 0
        assert summary.total_projected_annual_savings_usd > 0
        assert len(summary.types_breakdown) > 0
