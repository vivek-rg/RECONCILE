import pytest
from app.core.database import AsyncSessionLocal
from app.services.recommendation_service import recommendation_service
from app.schemas.recommendation import GenerateRecommendationRequestSchema
from app.models.recommendation import RecommendationScenario, RecommendationStatus


@pytest.mark.asyncio
async def test_generate_and_persist_recommendation():
    async with AsyncSessionLocal() as session:
        req = GenerateRecommendationRequestSchema(
            scenario_type="PRICE_SHOCK",
            trigger_parameters={
                "supplier_id": "SUP-001",
                "price_increase_percentage": 25.0,
                "product_ids": ["PROD-001"],
            },
            title="Price Shock Mitigation Plan: Apex Global",
        )
        rec = await recommendation_service.generate_and_persist(session, req)
        
        assert rec is not None
        assert rec.id is not None
        assert rec.scenario == RecommendationScenario.PRICE_SHOCK
        assert rec.status == RecommendationStatus.PROPOSED
        assert len(rec.alternatives) == 3
        
        # Verify 3 distinct alternatives created
        alt_names = [a.name for a in rec.alternatives]
        assert any("Balanced" in name for name in alt_names)
        assert any("Maximum Cost Savings" in name for name in alt_names)
        assert any("Maximum Resilience" in name for name in alt_names)
        
        # Verify primary selected alternative
        selected = [a for a in rec.alternatives if a.is_selected]
        assert len(selected) == 1
        assert "Balanced" in selected[0].name


@pytest.mark.asyncio
async def test_recommendation_alternative_selection():
    async with AsyncSessionLocal() as session:
        # 1. Generate recommendation
        req = GenerateRecommendationRequestSchema(
            scenario_type="DISRUPTION",
            trigger_parameters={
                "disrupted_supplier_id": "SUP-001",
                "expected_duration_days": 45,
            },
        )
        rec = await recommendation_service.generate_and_persist(session, req)
        
        # Find Strategy C (Resilience)
        strat_c = next(a for a in rec.alternatives if "Resilience" in a.name)
        
        # 2. Select alternative C
        updated_rec = await recommendation_service.select_alternative(
            session=session,
            rec_id=rec.id,
            alternative_id=strat_c.id,
        )
        
        assert updated_rec.status == RecommendationStatus.UNDER_REVIEW
        assert updated_rec.estimated_savings == strat_c.estimated_savings
        
        # Verify alternative flag updated
        new_selected = [a for a in updated_rec.alternatives if a.is_selected]
        assert len(new_selected) == 1
        assert new_selected[0].id == strat_c.id
