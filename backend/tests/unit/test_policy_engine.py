import pytest
from app.core.database import AsyncSessionLocal
from app.policies.policy_engine import policy_engine
from app.services.recommendation_service import recommendation_service
from app.schemas.recommendation import GenerateRecommendationRequestSchema
from app.schemas.policy import PolicyCreateSchema
from app.models.policy import PolicyType, PolicyEnforcementLevel


@pytest.mark.asyncio
async def test_policy_engine_listing():
    async with AsyncSessionLocal() as session:
        policies = await policy_engine.list_policies(session, active_only=True)
        assert len(policies) >= 5
        codes = [p.code for p in policies]
        assert "POL-MAX-ALLOC" in codes
        assert "POL-SPEND-LIMIT" in codes
        assert "POL-MIN-DIV" in codes


import uuid
from app.schemas.policy import PolicyUpdateSchema


@pytest.mark.asyncio
async def test_policy_creation_and_update():
    async with AsyncSessionLocal() as session:
        unique_id = uuid.uuid4().hex[:6]
        # 1. Create Policy
        new_pol = PolicyCreateSchema(
            name=f"Test ESG Baseline Policy {unique_id}",
            code=f"POL-TEST-ESG-{unique_id}",
            policy_type=PolicyType.ESG_COMPLIANCE_MINIMUM,
            enforcement_level=PolicyEnforcementLevel.WARNING,
            threshold_value=75.0,
            threshold_unit="SCORE",
            description="Suppliers must meet minimum ESG compliance score of 75.0.",
            rule_logic_expression="esg_score >= 75.0",
        )
        created = await policy_engine.create_policy(session, new_pol)
        assert created.id is not None
        assert created.code == f"POL-TEST-ESG-{unique_id}"
        assert created.threshold_value == 75.0

        # 2. Update Policy
        updated = await policy_engine.update_policy(
            session, created.id, PolicyUpdateSchema(threshold_value=80.0)
        )
        assert updated is not None
        assert updated.threshold_value == 80.0


@pytest.mark.asyncio
async def test_recommendation_policy_evaluation():
    async with AsyncSessionLocal() as session:
        # 1. Generate a test recommendation
        req = GenerateRecommendationRequestSchema(
            scenario_type="PRICE_SHOCK",
            trigger_parameters={
                "supplier_id": "SUP-001",
                "price_increase_percentage": 15.0,
                "product_ids": ["PROD-001"],
            },
            title="Policy Evaluation Unit Test Rec",
        )
        rec = await recommendation_service.generate_and_persist(session, req)

        # 2. Evaluate against all policies
        eval_summary = await policy_engine.evaluate_recommendation(session, rec.id)

        assert eval_summary.recommendation_id == rec.id
        assert eval_summary.total_policies_checked >= 5
        assert eval_summary.overall_status in ["COMPLIANT", "REQUIRES_APPROVAL", "AUTO_ELIGIBLE"]
        assert len(eval_summary.evaluations) >= 5

        # Verify evaluation details contain policy results
        eval_codes = [e.policy_code for e in eval_summary.evaluations]
        assert "POL-MAX-ALLOC" in eval_codes
