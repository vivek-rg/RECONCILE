"""Unit tests for Multi-Agent Orchestrator & Specialized Agents"""
import pytest
from app.core.database import AsyncSessionLocal
from app.agents.data_agent import data_agent
from app.agents.risk_agent import risk_agent
from app.agents.planning_agent import planning_agent
from app.agents.sourcing_agent import sourcing_agent
from app.agents.optimization_agent import optimization_agent
from app.agents.reasoning_agent import reasoning_agent


@pytest.mark.asyncio
async def test_data_agent_inspection():
    async with AsyncSessionLocal() as session:
        step = await data_agent.execute(session, "PRICE_SHOCK", {"supplier_code": "SUP-001"})
        assert step.agent_name == "Data Agent"
        assert step.status == "COMPLETED"
        assert step.output_payload["supplier_code"] == "SUP-001"
        assert len(step.output_payload["supplied_skus"]) > 0


@pytest.mark.asyncio
async def test_reasoning_agent_8_point_structure():
    data_out = {
        "supplier_code": "SUP-001",
        "supplier_name": "Apex Semiconductor Corp",
        "supplied_products_count": 4,
        "open_purchase_orders_count": 2,
    }
    risk_out = {"composite_risk_score": 58.5, "severity": "HIGH"}
    plan_out = {"minimum_runway_days": 24.5}
    source_out = {"qualified_alternative_vendors": ["SUP-002", "SUP-009"]}
    opt_out = {
        "cost_savings_usd": 12500.0,
        "cost_savings_pct": 8.5,
        "risk_reduction_points": 14.0,
        "active_suppliers_count": 2,
    }
    params = {"price_increase_pct": 15.0}

    step_out, explanation = reasoning_agent.execute(
        "PRICE_SHOCK", data_out, risk_out, plan_out, source_out, opt_out, params
    )
    assert step_out.agent_name == "Reasoning Agent"
    assert step_out.status == "COMPLETED"
    assert len(explanation.what_changed) > 0
    assert len(explanation.why_it_matters) > 0
    assert len(explanation.what_is_affected) > 0
    assert len(explanation.what_alternatives_exist) > 0
    assert len(explanation.what_optimization_recommends) > 0
    assert len(explanation.what_is_expected_impact) > 0
    assert len(explanation.what_constraints_considered) > 0
    assert len(explanation.recommended_action) > 0
    assert "1. What Changed:" in explanation.full_narrative
