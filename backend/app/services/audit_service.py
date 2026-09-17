import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog, AuditAction, Outcome, Feedback
from app.models.recommendation import Recommendation
from app.schemas.audit import (
    AuditLogSchema,
    AuditTimelineSchema,
    AuditTimelineEventSchema,
    OutcomeCreateSchema,
    OutcomeSchema,
    OutcomeSummaryAnalyticsSchema,
    FeedbackCreateSchema,
    FeedbackSchema,
)


class AuditService:
    """
    Service layer for Immutable Audit Trails, Realized Outcome Tracking,
    Accuracy Analytics, and Closed-Loop Model Calibration Feedback.
    """

    async def query_audit_logs(
        self,
        session: AsyncSession,
        action: Optional[AuditAction] = None,
        actor_type: Optional[str] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[AuditLogSchema]:
        """Query audit logs with multi-field filtering and pagination."""
        stmt = select(AuditLog).order_by(AuditLog.timestamp.desc())

        if action:
            stmt = stmt.where(AuditLog.action == action)
        if actor_type:
            stmt = stmt.where(AuditLog.actor_type.ilike(f"%{actor_type}%"))
        if entity_type:
            stmt = stmt.where(AuditLog.entity_type == entity_type)
        if entity_id:
            stmt = stmt.where(AuditLog.entity_id == entity_id)

        stmt = stmt.limit(limit).offset(offset)
        res = await session.execute(stmt)
        logs = res.scalars().all()
        return [AuditLogSchema.model_validate(log) for log in logs]

    async def get_entity_timeline(
        self,
        session: AsyncSession,
        entity_type: str,
        entity_id: str,
    ) -> AuditTimelineSchema:
        """
        Reconstruct chronological lifecycle timeline for any supply chain entity,
        recommendation, or execution batch.
        """
        stmt = (
            select(AuditLog)
            .where(
                or_(
                    (AuditLog.entity_type == entity_type) & (AuditLog.entity_id == entity_id),
                    AuditLog.entity_id == entity_id,
                )
            )
            .order_by(AuditLog.timestamp.asc())
        )
        res = await session.execute(stmt)
        logs = res.scalars().all()

        events = [
            AuditTimelineEventSchema(
                timestamp=l.timestamp,
                action=l.action,
                actor_type=l.actor_type,
                actor_id=l.actor_id,
                summary=l.summary,
                metadata=l.metadata_json or {},
            )
            for l in logs
        ]

        return AuditTimelineSchema(
            entity_type=entity_type,
            entity_id=entity_id,
            total_events=len(events),
            events=events,
        )

    async def record_outcome(
        self,
        session: AsyncSession,
        payload: OutcomeCreateSchema,
    ) -> OutcomeSchema:
        """
        Record realized post-execution performance metrics against predicted baselines.
        """
        rec_res = await session.execute(
            select(Recommendation).where(Recommendation.id == payload.recommendation_id)
        )
        rec = rec_res.scalar_one_or_none()
        if not rec:
            raise ValueError(f"Recommendation with ID '{payload.recommendation_id}' not found.")

        pred_savings = rec.estimated_savings
        variance = round(payload.actual_savings - pred_savings, 2)
        pred_risk = 35.0
        pred_service = round(95.0 + rec.service_level_delta, 1)

        outcome_id = str(uuid.uuid4())
        outcome = Outcome(
            id=outcome_id,
            recommendation_id=payload.recommendation_id,
            execution_id=payload.execution_id,
            predicted_savings=pred_savings,
            actual_savings=payload.actual_savings,
            savings_variance=variance,
            predicted_risk_score=pred_risk,
            actual_risk_score=payload.actual_risk_score,
            predicted_service_level=pred_service,
            actual_service_level=payload.actual_service_level,
            actual_otif_pct=payload.actual_otif_pct,
            cycle_time_hours=payload.cycle_time_hours,
            realized_date=datetime.utcnow(),
            notes=payload.notes,
        )
        session.add(outcome)

        # Log Audit Record
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action=AuditAction.OUTCOME_RECORDED,
            actor_type="SYSTEM:AuditReconciliationEngine",
            entity_type="OUTCOME",
            entity_id=outcome_id,
            summary=f"Realized outcome recorded for '{rec.title}'. Actual Savings: ${payload.actual_savings:,.2f} (Variance: ${variance:,.2f}).",
            metadata_json={
                "recommendation_id": rec.id,
                "predicted_savings": pred_savings,
                "actual_savings": payload.actual_savings,
                "variance": variance,
                "actual_otif": payload.actual_otif_pct,
            },
        )
        session.add(audit)
        await session.commit()
        await session.refresh(outcome)

        return OutcomeSchema.model_validate(outcome)

    async def get_outcomes_analytics(
        self, session: AsyncSession
    ) -> OutcomeSummaryAnalyticsSchema:
        """Compute aggregate outcome analytics, realization ratios, and prediction accuracy."""
        stmt = select(Outcome).order_by(Outcome.created_at.desc())
        res = await session.execute(stmt)
        outcomes = res.scalars().all()

        if not outcomes:
            return OutcomeSummaryAnalyticsSchema(
                total_outcomes_tracked=0,
                cumulative_predicted_savings_usd=0.0,
                cumulative_actual_savings_usd=0.0,
                overall_savings_realization_pct=100.0,
                average_prediction_accuracy_pct=100.0,
                average_actual_otif_pct=98.0,
                average_cycle_time_hours=1.5,
                outcomes=[],
            )

        total_count = len(outcomes)
        cum_pred = sum(o.predicted_savings for o in outcomes)
        cum_act = sum(o.actual_savings for o in outcomes)
        realization_pct = (cum_act / cum_pred * 100.0) if cum_pred > 0 else 100.0

        # Calculate prediction accuracy per record (1 - |pred - act| / max(pred, act))
        accuracies = []
        for o in outcomes:
            denom = max(o.predicted_savings, o.actual_savings, 1.0)
            diff = abs(o.predicted_savings - o.actual_savings)
            acc = max(0.0, (1.0 - (diff / denom))) * 100.0
            accuracies.append(acc)

        avg_acc = sum(accuracies) / total_count if total_count > 0 else 100.0
        avg_otif = sum(o.actual_otif_pct for o in outcomes) / total_count
        avg_cycle = sum(o.cycle_time_hours for o in outcomes) / total_count

        return OutcomeSummaryAnalyticsSchema(
            total_outcomes_tracked=total_count,
            cumulative_predicted_savings_usd=round(cum_pred, 2),
            cumulative_actual_savings_usd=round(cum_act, 2),
            overall_savings_realization_pct=round(realization_pct, 1),
            average_prediction_accuracy_pct=round(avg_acc, 1),
            average_actual_otif_pct=round(avg_otif, 1),
            average_cycle_time_hours=round(avg_cycle, 2),
            outcomes=[OutcomeSchema.model_validate(o) for o in outcomes],
        )

    async def submit_feedback(
        self, session: AsyncSession, payload: FeedbackCreateSchema
    ) -> FeedbackSchema:
        """Capture user qualitative evaluation and parameter calibration advice."""
        rec_res = await session.execute(
            select(Recommendation).where(Recommendation.id == payload.recommendation_id)
        )
        rec = rec_res.scalar_one_or_none()
        if not rec:
            raise ValueError(f"Recommendation with ID '{payload.recommendation_id}' not found.")

        fb_id = str(uuid.uuid4())
        feedback = Feedback(
            id=fb_id,
            recommendation_id=payload.recommendation_id,
            rating=payload.rating,
            feedback_text=payload.feedback_text,
            recommended_model_adjustment=payload.recommended_model_adjustment,
            reviewed_by_admin=False,
        )
        session.add(feedback)

        # Audit Entry
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action=AuditAction.FEEDBACK_CAPTURED,
            actor_type="USER:Stakeholder",
            entity_type="FEEDBACK",
            entity_id=fb_id,
            summary=f"User feedback captured for '{rec.title}': {payload.rating}/5 stars. Feedback: '{payload.feedback_text[:80]}...'",
            metadata_json={
                "recommendation_id": rec.id,
                "rating": payload.rating,
                "recommended_model_adjustment": payload.recommended_model_adjustment,
            },
        )
        session.add(audit)
        await session.commit()
        await session.refresh(feedback)

        return FeedbackSchema.model_validate(feedback)

    async def list_feedback(
        self, session: AsyncSession, limit: int = 50
    ) -> List[FeedbackSchema]:
        """Fetch stakeholder feedback submissions."""
        stmt = select(Feedback).order_by(Feedback.created_at.desc()).limit(limit)
        res = await session.execute(stmt)
        feedbacks = res.scalars().all()
        return [FeedbackSchema.model_validate(f) for f in feedbacks]


audit_service = AuditService()
