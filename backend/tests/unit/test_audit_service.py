import pytest
from app.core.database import AsyncSessionLocal
from app.services.recommendation_service import recommendation_service
from app.services.audit_service import audit_service
from app.schemas.recommendation import GenerateRecommendationRequestSchema
from app.schemas.audit import OutcomeCreateSchema, FeedbackCreateSchema
from app.models.audit import AuditAction


@pytest.mark.asyncio
async def test_audit_service_query_and_timeline():
    async with AsyncSessionLocal() as session:
        # 1. Query audit logs
        logs = await audit_service.query_audit_logs(session, limit=20)
        assert len(logs) >= 1
        assert logs[0].id is not None
        assert logs[0].action is not None

        # 2. Generate a recommendation to generate traceable audit events
        rec = await recommendation_service.generate_and_persist(
            session,
            GenerateRecommendationRequestSchema(
                scenario_type="PRICE_SHOCK",
                trigger_parameters={
                    "supplier_id": "SUP-001",
                    "price_increase_percentage": 10.0,
                    "product_ids": ["PROD-001"],
                },
                title="Audit Trail Unit Test Recommendation",
            ),
        )

        # 3. Retrieve Timeline
        timeline = await audit_service.get_entity_timeline(
            session,
            entity_type="RECOMMENDATION",
            entity_id=rec.id,
        )
        assert timeline.total_events >= 1
        assert timeline.entity_id == rec.id
        assert any(e.action == AuditAction.RECOMMENDATION_GENERATED for e in timeline.events)


@pytest.mark.asyncio
async def test_outcome_and_feedback_lifecycle():
    async with AsyncSessionLocal() as session:
        # 1. Generate recommendation
        rec = await recommendation_service.generate_and_persist(
            session,
            GenerateRecommendationRequestSchema(
                scenario_type="PRICE_SHOCK",
                trigger_parameters={
                    "supplier_id": "SUP-001",
                    "price_increase_percentage": 25.0,
                    "product_ids": ["PROD-001"],
                },
                title="Outcome & Feedback Test Rec",
            ),
        )

        # 2. Record Realized Outcome
        target_savings = 30000.0
        outcome_payload = OutcomeCreateSchema(
            recommendation_id=rec.id,
            actual_savings=target_savings,
            actual_risk_score=32.0,
            actual_service_level=97.5,
            actual_otif_pct=98.1,
            cycle_time_hours=1.8,
            notes="Outcome tracked 30 days post-switch.",
        )
        outcome = await audit_service.record_outcome(session, outcome_payload)
        assert outcome.id is not None
        assert outcome.recommendation_id == rec.id
        assert outcome.actual_savings == target_savings
        assert outcome.savings_variance == round(outcome_payload.actual_savings - rec.estimated_savings, 2)

        # 3. Get Outcome Analytics
        analytics = await audit_service.get_outcomes_analytics(session)
        assert analytics.total_outcomes_tracked >= 1
        assert any(o.id == outcome.id for o in analytics.outcomes)
        assert isinstance(analytics.cumulative_actual_savings_usd, float)

        # 4. Submit Feedback
        feedback_payload = FeedbackCreateSchema(
            recommendation_id=rec.id,
            rating=5,
            feedback_text="Excellent re-allocation plan, delivered on time without stockouts.",
            recommended_model_adjustment="Keep current lead-time padding for Taiwan suppliers.",
        )
        feedback = await audit_service.submit_feedback(session, feedback_payload)
        assert feedback.id is not None
        assert feedback.rating == 5
        assert feedback.recommendation_id == rec.id
