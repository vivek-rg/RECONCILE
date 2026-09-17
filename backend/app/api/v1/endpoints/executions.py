from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.execution_service import execution_service
from app.schemas.execution import (
    ExecuteRecommendationRequestSchema,
    ExecutionSchema,
    ExecutionListSummarySchema,
)

router = APIRouter(prefix="/executions", tags=["Simulated Execution & Downstream Orchestration"])


@router.post("/execute/{recommendation_id}", response_model=ExecutionSchema, status_code=status.HTTP_201_CREATED)
async def execute_recommendation(
    recommendation_id: str,
    req: ExecuteRecommendationRequestSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Execute an approved supply chain recommendation into simulated downstream enterprise systems:
    - Generates new ERP Purchase Orders with reallocated volumes
    - Modifies existing purchase orders
    - Dispatches vendor RFQ bid packages
    - Reroutes shipments via TMS
    - Synchronizes safety stock buffers with WMS
    """
    try:
        return await execution_service.execute_recommendation(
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
            detail=f"Execution failed: {str(e)}",
        )


@router.get("", response_model=List[ExecutionListSummarySchema])
async def list_executions(
    limit: int = Query(50, ge=1, le=200, description="Max execution records to return"),
    db: AsyncSession = Depends(get_db),
):
    """
    List all historical downstream enterprise execution batches.
    """
    return await execution_service.list_executions(session=db, limit=limit)


@router.get("/{execution_id}", response_model=ExecutionSchema)
async def get_execution_detail(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get in-depth execution trace including all discrete downstream action items, ERP confirmation tokens, and timestamps.
    """
    execution = await execution_service.get_execution_detail(session=db, execution_id=execution_id)
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution with ID '{execution_id}' not found.",
        )
    return execution
