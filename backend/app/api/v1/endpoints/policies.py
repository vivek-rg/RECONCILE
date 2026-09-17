from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.policies.policy_engine import policy_engine
from app.schemas.policy import (
    PolicySchema,
    PolicyCreateSchema,
    PolicyUpdateSchema,
    PolicyEvaluationSummarySchema,
)

router = APIRouter(prefix="/policies", tags=["Policy & Governance Engine"])


@router.get("", response_model=List[PolicySchema])
async def list_policies(
    active_only: bool = Query(False, description="Filter for only active policies"),
    db: AsyncSession = Depends(get_db),
):
    """
    List all corporate supply chain governance policies and execution thresholds.
    """
    return await policy_engine.list_policies(session=db, active_only=active_only)


@router.post("", response_model=PolicySchema, status_code=status.HTTP_201_CREATED)
async def create_policy(
    req: PolicyCreateSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new governance policy rule (e.g. maximum allocation cap, spend limit, risk threshold).
    """
    try:
        return await policy_engine.create_policy(session=db, payload=req)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create policy: {str(e)}",
        )


@router.put("/{policy_id}", response_model=PolicySchema)
async def update_policy(
    policy_id: str,
    req: PolicyUpdateSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Update an existing governance policy threshold or activation status.
    """
    updated = await policy_engine.update_policy(session=db, policy_id=policy_id, payload=req)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Policy with ID '{policy_id}' not found.",
        )
    return updated


@router.post("/evaluate/{recommendation_id}", response_model=PolicyEvaluationSummarySchema)
async def evaluate_recommendation_policies(
    recommendation_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Run exhaustive policy evaluation for a recommendation against all active governance rules.
    Identifies violations, mandatory overrides required, and autonomous execution eligibility.
    """
    try:
        return await policy_engine.evaluate_recommendation(
            session=db, recommendation_id=recommendation_id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error evaluating policies: {str(e)}",
        )
