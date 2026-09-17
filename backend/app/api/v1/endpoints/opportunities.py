from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.opportunity import Opportunity, OpportunityType, OpportunityStatus
from app.schemas.opportunity import (
    OpportunitySchema,
    OpportunitySummarySchema,
    OpportunityScanResponseSchema,
)
from app.engines.opportunity.opportunity_engine import opportunity_engine

router = APIRouter()


@router.get("/opportunities", response_model=List[OpportunitySchema], tags=["Opportunity Engine & Savings"])
async def list_opportunities(
    opp_type: Optional[OpportunityType] = Query(None, alias="type", description="Filter by opportunity type"),
    status_filter: Optional[OpportunityStatus] = Query(None, alias="status", description="Filter by status"),
    min_savings: Optional[float] = Query(None, description="Minimum estimated annual savings in USD"),
    db: AsyncSession = Depends(get_db),
):
    """Query prioritized cost-saving, diversification, and inventory optimization opportunities."""
    stmt = select(Opportunity).order_by(Opportunity.estimated_annual_savings.desc())
    if opp_type:
        stmt = stmt.where(Opportunity.type == opp_type)
    if status_filter:
        stmt = stmt.where(Opportunity.status == status_filter)
    if min_savings is not None:
        stmt = stmt.where(Opportunity.estimated_annual_savings >= min_savings)

    result = await db.execute(stmt)
    opps = result.scalars().all()

    return [
        OpportunitySchema(
            id=o.id,
            title=o.title,
            type=o.type,
            status=o.status,
            estimated_annual_savings=o.estimated_annual_savings,
            currency=o.currency,
            confidence_score=o.confidence_score,
            implementation_effort=o.implementation_effort,
            primary_supplier_id=o.primary_supplier_id,
            target_supplier_id=o.target_supplier_id,
            product_id=o.product_id,
            description=o.description,
            risk_tradeoff_notes=o.risk_tradeoff_notes,
            details=o.details or {},
            created_at=o.created_at,
        )
        for o in opps
    ]


@router.get("/opportunities/summary", response_model=OpportunitySummarySchema, tags=["Opportunity Engine & Savings"])
async def get_opportunity_summary(db: AsyncSession = Depends(get_db)):
    """Get summarized opportunity pipeline and projected annual savings."""
    return await opportunity_engine.get_opportunity_summary(db)


@router.post("/opportunities/scan", response_model=OpportunityScanResponseSchema, tags=["Opportunity Engine & Savings"])
async def trigger_opportunity_scan(db: AsyncSession = Depends(get_db)):
    """Trigger automated scan to detect supplier switching, diversification, and holding cost reductions."""
    return await opportunity_engine.scan_and_identify_opportunities(db)
