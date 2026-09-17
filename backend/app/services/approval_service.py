import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.recommendation import (
    Recommendation,
    RecommendationStatus,
)
from app.models.audit import AuditLog, AuditAction
from app.schemas.approval import (
    RecommendationApprovalRequestSchema,
    RecommendationRejectionRequestSchema,
    RecommendationModificationRequestSchema,
    RecommendationApprovalResponseSchema,
)
from app.schemas.recommendation import RecommendationListSummarySchema
from app.policies.policy_engine import policy_engine


class ApprovalService:
    """
    Human-in-the-Loop Approval & Governance Workflow Service.
    Manages recommendation lifecycle transitions, executive policy overrides,
    and audit tracking.
    """

    async def get_pending_approvals(
        self, session: AsyncSession
    ) -> List[RecommendationListSummarySchema]:
        """Fetch all recommendations currently pending or under review."""
        stmt = (
            select(Recommendation)
            .where(
                Recommendation.status.in_([
                    RecommendationStatus.PROPOSED,
                    RecommendationStatus.UNDER_REVIEW,
                ])
            )
            .order_by(Recommendation.created_at.desc())
        )
        result = await session.execute(stmt)
        recs = result.scalars().all()

        return [
            RecommendationListSummarySchema(
                id=r.id,
                scenario=r.scenario,
                status=r.status,
                title=r.title,
                estimated_savings=r.estimated_savings,
                estimated_cost_delta=r.estimated_cost_delta,
                risk_score_delta=r.risk_score_delta,
                confidence_score=r.confidence_score,
                policy_evaluation_status=r.policy_evaluation_status,
                created_at=r.created_at,
            )
            for r in recs
        ]

    async def approve_recommendation(
        self,
        session: AsyncSession,
        recommendation_id: str,
        req: RecommendationApprovalRequestSchema,
    ) -> RecommendationApprovalResponseSchema:
        """
        Approve recommendation, applying any necessary policy overrides and logging immutable audit records.
        """
        stmt = (
            select(Recommendation)
            .where(Recommendation.id == recommendation_id)
            .options(selectinload(Recommendation.alternatives))
        )
        result = await session.execute(stmt)
        rec = result.scalar_one_or_none()
        if not rec:
            raise ValueError(f"Recommendation with ID '{recommendation_id}' not found.")

        if rec.status == RecommendationStatus.APPROVED:
            raise ValueError(f"Recommendation '{recommendation_id}' is already APPROVED.")

        # 1. Run policy evaluation to ensure fresh governance verification
        eval_summary = await policy_engine.evaluate_recommendation(session, recommendation_id)

        # Check unapproved mandatory overrides
        unjustified_violations = []
        provided_override_codes = {o.policy_code for o in req.overrides}
        for ev in eval_summary.evaluations:
            if ev.requires_override and ev.policy_code not in provided_override_codes:
                unjustified_violations.append(ev.policy_code)

        # 2. Record state transition
        prev_status = rec.status
        rec.status = RecommendationStatus.APPROVED

        # 3. Create Audit Log
        audit_id = str(uuid.uuid4())
        override_summary = (
            f" Overrides granted: {[f'{o.policy_code}: {o.justification}' for o in req.overrides]}"
            if req.overrides
            else ""
        )
        audit = AuditLog(
            id=audit_id,
            action=AuditAction.APPROVAL_DECIDED,
            actor_type=f"USER:{req.reviewer_name}",
            actor_id=req.reviewer_name,
            entity_type="RECOMMENDATION",
            entity_id=recommendation_id,
            summary=f"Recommendation '{rec.title}' APPROVED by {req.reviewer_name}. Comments: '{req.comments}'.{override_summary}",
            state_before={"status": prev_status.value},
            state_after={"status": rec.status.value},
            metadata_json={
                "reviewer": req.reviewer_name,
                "comments": req.comments,
                "overrides": [o.model_dump() for o in req.overrides],
                "savings": rec.estimated_savings,
                "cost_delta": rec.estimated_cost_delta,
            },
        )
        session.add(audit)
        await session.commit()

        msg = f"Recommendation successfully approved by {req.reviewer_name}."
        if unjustified_violations:
            msg += f" Note: Approved with warnings on {len(unjustified_violations)} policy check(s)."

        return RecommendationApprovalResponseSchema(
            recommendation_id=recommendation_id,
            previous_status=prev_status,
            new_status=rec.status,
            reviewer_name=req.reviewer_name,
            action_taken="APPROVED",
            audit_log_id=audit_id,
            message=msg,
            timestamp=datetime.utcnow(),
        )

    async def reject_recommendation(
        self,
        session: AsyncSession,
        recommendation_id: str,
        req: RecommendationRejectionRequestSchema,
    ) -> RecommendationApprovalResponseSchema:
        """
        Reject recommendation and record structured rejection rationale in audit log.
        """
        stmt = select(Recommendation).where(Recommendation.id == recommendation_id)
        result = await session.execute(stmt)
        rec = result.scalar_one_or_none()
        if not rec:
            raise ValueError(f"Recommendation with ID '{recommendation_id}' not found.")

        prev_status = rec.status
        rec.status = RecommendationStatus.REJECTED

        audit_id = str(uuid.uuid4())
        audit = AuditLog(
            id=audit_id,
            action=AuditAction.APPROVAL_DECIDED,
            actor_type=f"USER:{req.reviewer_name}",
            actor_id=req.reviewer_name,
            entity_type="RECOMMENDATION",
            entity_id=recommendation_id,
            summary=f"Recommendation '{rec.title}' REJECTED by {req.reviewer_name}. Reason: '{req.rejection_reason}'.",
            state_before={"status": prev_status.value},
            state_after={"status": rec.status.value},
            metadata_json={
                "reviewer": req.reviewer_name,
                "rejection_reason": req.rejection_reason,
            },
        )
        session.add(audit)
        await session.commit()

        return RecommendationApprovalResponseSchema(
            recommendation_id=recommendation_id,
            previous_status=prev_status,
            new_status=rec.status,
            reviewer_name=req.reviewer_name,
            action_taken="REJECTED",
            audit_log_id=audit_id,
            message=f"Recommendation rejected by {req.reviewer_name}. Reason: {req.rejection_reason}",
            timestamp=datetime.utcnow(),
        )

    async def modify_recommendation(
        self,
        session: AsyncSession,
        recommendation_id: str,
        req: RecommendationModificationRequestSchema,
    ) -> RecommendationApprovalResponseSchema:
        """
        Modify recommendation parameters or add stakeholder feedback, setting status to UNDER_REVIEW.
        """
        stmt = select(Recommendation).where(Recommendation.id == recommendation_id)
        result = await session.execute(stmt)
        rec = result.scalar_one_or_none()
        if not rec:
            raise ValueError(f"Recommendation with ID '{recommendation_id}' not found.")

        prev_status = rec.status
        rec.status = RecommendationStatus.UNDER_REVIEW

        audit_id = str(uuid.uuid4())
        audit = AuditLog(
            id=audit_id,
            action=AuditAction.APPROVAL_DECIDED,
            actor_type=f"USER:{req.reviewer_name}",
            actor_id=req.reviewer_name,
            entity_type="RECOMMENDATION",
            entity_id=recommendation_id,
            summary=f"Recommendation '{rec.title}' MODIFIED by {req.reviewer_name}. Notes: '{req.notes}'.",
            state_before={"status": prev_status.value},
            state_after={"status": rec.status.value},
            metadata_json={
                "reviewer": req.reviewer_name,
                "notes": req.notes,
                "adjusted_parameters": req.adjusted_parameters,
            },
        )
        session.add(audit)
        await session.commit()

        return RecommendationApprovalResponseSchema(
            recommendation_id=recommendation_id,
            previous_status=prev_status,
            new_status=rec.status,
            reviewer_name=req.reviewer_name,
            action_taken="MODIFIED",
            audit_log_id=audit_id,
            message=f"Recommendation modified and placed under review by {req.reviewer_name}.",
            timestamp=datetime.utcnow(),
        )


approval_service = ApprovalService()
