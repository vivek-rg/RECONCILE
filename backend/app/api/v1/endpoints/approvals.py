from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.approval_service import approval_service
from app.schemas.approval import (
    RecommendationApprovalRequestSchema,
    RecommendationRejectionRequestSchema,
    RecommendationModificationRequestSchema,
    RecommendationApprovalResponseSchema,
)
from app.schemas.recommendation import RecommendationListSummarySchema

router = APIRouter(prefix="/approvals", tags=["Human-in-the-Loop Governance & Approvals"])


@router.get("/pending", response_model=List[RecommendationListSummarySchema])
async def list_pending_approvals(
    db: AsyncSession = Depends(get_db),
):
    """
    List all optimization recommendations requiring human stakeholder review or executive approval.
    """
    return await approval_service.get_pending_approvals(session=db)


@router.post("/{recommendation_id}/approve", response_model=RecommendationApprovalResponseSchema)
async def approve_recommendation(
    recommendation_id: str,
    req: RecommendationApprovalRequestSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Approve an optimization recommendation. If policy thresholds are breached,
    mandatory policy overrides with business justifications are recorded in the audit log.
    """
    try:
        return await approval_service.approve_recommendation(
            session=db,
            recommendation_id=recommendation_id,
            req=req,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Approval failed: {str(e)}",
        )


@router.post("/{recommendation_id}/reject", response_model=RecommendationApprovalResponseSchema)
async def reject_recommendation(
    recommendation_id: str,
    req: RecommendationRejectionRequestSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Reject an optimization recommendation with documented rationale.
    """
    try:
        return await approval_service.reject_recommendation(
            session=db,
            recommendation_id=recommendation_id,
            req=req,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Rejection failed: {str(e)}",
        )


@router.post("/{recommendation_id}/modify", response_model=RecommendationApprovalResponseSchema)
async def modify_recommendation(
    recommendation_id: str,
    req: RecommendationModificationRequestSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Request parameter modifications or enter comments, moving recommendation back into UNDER_REVIEW.
    """
    try:
        return await approval_service.modify_recommendation(
            session=db,
            recommendation_id=recommendation_id,
            req=req,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Modification failed: {str(e)}",
        )
