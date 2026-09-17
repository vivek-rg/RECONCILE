"""FastAPI routes for Optimization Recommendations and 4-Agent Pipeline Execution."""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_async_db, get_sync_db
from app.models.recommendation import Recommendation
from app.schemas.recommendation import RecommendationResponse
from app.agents.supervisor_agent import supervisor_agent

router = APIRouter()


class PipelineTriggerRequest(BaseModel):
    event_id: str


@router.post("/recommendations/pipeline", response_model=RecommendationResponse)
async def trigger_agent_pipeline(
    payload: PipelineTriggerRequest,
    db: AsyncSession = Depends(get_async_db),
):
    """Trigger the end-to-end 4-Agent resolution workflow (Supervisor -> Monitoring -> Sourcing -> Reasoning)."""
    sync_db = get_sync_db()
    try:
        rec = supervisor_agent.run_pipeline(payload.event_id, db=sync_db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        sync_db.close()

    # Query with eager loading for async response
    query = (
        select(Recommendation)
        .options(selectinload(Recommendation.actions), selectinload(Recommendation.rfq_messages))
        .where(Recommendation.id == rec.id)
    )
    result = await db.execute(query)
    saved_rec = result.scalars().first()
    return saved_rec


@router.get("/recommendations", response_model=List[RecommendationResponse])
async def list_recommendations(
    event_id: Optional[str] = Query(None, description="Filter by disruption event ID"),
    status: Optional[str] = Query(None, description="Filter by status (e.g. pending_review, approved)"),
    db: AsyncSession = Depends(get_async_db),
):
    """List generated sourcing recommendations."""
    query = (
        select(Recommendation)
        .options(selectinload(Recommendation.actions), selectinload(Recommendation.rfq_messages))
        .order_by(Recommendation.generated_at.desc())
    )
    if event_id:
        query = query.where(Recommendation.disruption_event_id == event_id)
    if status:
        query = query.where(Recommendation.status == status)

    result = await db.execute(query)
    recs = result.scalars().all()
    return recs


@router.get("/recommendations/{recommendation_id}", response_model=RecommendationResponse)
async def get_recommendation_detail(
    recommendation_id: str,
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve detailed recommendation, MCDA score breakdown, and RFQ message logs."""
    query = (
        select(Recommendation)
        .options(selectinload(Recommendation.actions), selectinload(Recommendation.rfq_messages))
        .where(Recommendation.id == recommendation_id)
    )
    result = await db.execute(query)
    rec = result.scalars().first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    return rec
