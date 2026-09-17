from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.audit_service import audit_service
from app.models.audit import AuditAction
from app.schemas.audit import (
    AuditLogSchema,
    AuditTimelineSchema,
    OutcomeCreateSchema,
    OutcomeSchema,
    OutcomeSummaryAnalyticsSchema,
    FeedbackCreateSchema,
    FeedbackSchema,
)

router = APIRouter(prefix="/audit", tags=["Audit, Outcomes & Continuous Feedback"])


@router.get("/logs", response_model=List[AuditLogSchema])
async def query_audit_logs(
    action: Optional[AuditAction] = Query(None, description="Filter by audit action enum"),
    actor_type: Optional[str] = Query(None, description="Filter by actor type (e.g. SYSTEM, USER, AGENT)"),
    entity_type: Optional[str] = Query(None, description="Filter by entity type (e.g. RECOMMENDATION, EXECUTION)"),
    entity_id: Optional[str] = Query(None, description="Filter by target entity ID"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """
    Query the immutable platform audit log with granular multi-vector filtering.
    """
    return await audit_service.query_audit_logs(
        session=db,
        action=action,
        actor_type=actor_type,
        entity_type=entity_type,
        entity_id=entity_id,
        limit=limit,
        offset=offset,
    )


@router.get("/timeline/{entity_type}/{entity_id}", response_model=AuditTimelineSchema)
async def get_entity_timeline(
    entity_type: str,
    entity_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Reconstruct the complete chronological timeline and audit trail for any supply chain artifact.
    """
    return await audit_service.get_entity_timeline(
        session=db,
        entity_type=entity_type,
        entity_id=entity_id,
    )


@router.post("/outcomes", response_model=OutcomeSchema, status_code=status.HTTP_201_CREATED)
async def record_realized_outcome(
    req: OutcomeCreateSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Record realized post-execution performance metrics against predicted optimization benchmarks.
    """
    try:
        return await audit_service.record_outcome(session=db, payload=req)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to record outcome: {str(e)}",
        )


@router.get("/outcomes/analytics", response_model=OutcomeSummaryAnalyticsSchema)
async def get_outcomes_analytics(
    db: AsyncSession = Depends(get_db),
):
    """
    Get executive summary analytics: realization ratios, model prediction accuracy, and OTIF scores.
    """
    return await audit_service.get_outcomes_analytics(session=db)


@router.post("/feedback", response_model=FeedbackSchema, status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    req: FeedbackCreateSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Submit qualitative feedback and recommended model calibration adjustments.
    """
    try:
        return await audit_service.submit_feedback(session=db, payload=req)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit feedback: {str(e)}",
        )


@router.get("/feedback", response_model=List[FeedbackSchema])
async def list_feedback(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """
    List stakeholder feedback and continuous learning submissions.
    """
    return await audit_service.list_feedback(session=db, limit=limit)
