from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.recommendation_service import recommendation_service
from app.schemas.recommendation import (
    RecommendationDetailSchema,
    RecommendationListSummarySchema,
    SelectAlternativeRequestSchema,
    GenerateRecommendationRequestSchema,
)

router = APIRouter(prefix="/recommendations", tags=["Recommendations & Decision Intelligence"])


@router.get("", response_model=List[RecommendationListSummarySchema])
async def list_recommendations(
    scenario: Optional[str] = Query(None, description="Filter by scenario type (e.g. PRICE_SHOCK, DISRUPTION, DEMAND_SURGE, CONCENTRATION)"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by recommendation status (e.g. PROPOSED, UNDER_REVIEW, APPROVED)"),
    min_savings: Optional[float] = Query(None, description="Minimum estimated cost savings in USD"),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve a list of supply chain optimization recommendations with high-level financial & risk summaries.
    """
    return await recommendation_service.list_recommendations(
        session=db,
        scenario=scenario,
        status_filter=status_filter,
        min_savings=min_savings,
    )


@router.get("/{rec_id}", response_model=RecommendationDetailSchema)
async def get_recommendation_detail(
    rec_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get in-depth recommendation details including:
    - 8-point grounded reasoning and narrative explanation
    - Affected entities and blast radius
    - 3 candidate strategy alternatives (Balanced, Aggressive Cost, Maximum Resilience)
    - Financial & risk deltas
    """
    rec = await recommendation_service.get_recommendation_detail(db, rec_id)
    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation with ID '{rec_id}' not found.",
        )
    return rec


@router.post("/{rec_id}/select-alternative", response_model=RecommendationDetailSchema)
async def select_alternative(
    rec_id: str,
    req: SelectAlternativeRequestSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Select an alternative candidate strategy for a recommendation (e.g., switch from Balanced to Maximum Resilience).
    """
    try:
        return await recommendation_service.select_alternative(
            session=db,
            rec_id=rec_id,
            alternative_id=req.alternative_id,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/generate", response_model=RecommendationDetailSchema, status_code=status.HTTP_201_CREATED)
async def generate_recommendation(
    req: GenerateRecommendationRequestSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Execute the multi-agent orchestrator across data, risk, sourcing, planning, and OR-Tools optimization,
    and persist a fully explainable Recommendation object with 3 candidate alternatives.
    """
    try:
        return await recommendation_service.generate_and_persist(db, req)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate recommendation: {str(e)}",
        )
