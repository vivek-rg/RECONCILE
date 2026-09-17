from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.risk import RiskEvent, RiskCategory, RiskSeverity, RiskStatus
from app.schemas.risk import (
    RiskEventSchema,
    SupplyChainRiskSummarySchema,
    RiskScanResponseSchema,
)
from app.engines.risk.risk_engine import risk_engine

router = APIRouter()


@router.get("/risks", response_model=List[RiskEventSchema], tags=["Risk Engine & Intelligence"])
async def list_risks(
    category: Optional[RiskCategory] = Query(None, description="Filter by risk category"),
    severity: Optional[RiskSeverity] = Query(None, description="Filter by severity: LOW, MEDIUM, HIGH, CRITICAL"),
    status_filter: Optional[RiskStatus] = Query(None, alias="status", description="Filter by status: DETECTED, MITIGATING, RESOLVED"),
    min_score: Optional[float] = Query(None, description="Minimum composite risk score (0-100)"),
    db: AsyncSession = Depends(get_db),
):
    """Query active and historical supply chain risk events."""
    stmt = select(RiskEvent).order_by(RiskEvent.composite_risk_score.desc())
    if category:
        stmt = stmt.where(RiskEvent.category == category)
    if severity:
        stmt = stmt.where(RiskEvent.severity == severity)
    if status_filter:
        stmt = stmt.where(RiskEvent.status == status_filter)
    if min_score is not None:
        stmt = stmt.where(RiskEvent.composite_risk_score >= min_score)

    result = await db.execute(stmt)
    risks = result.scalars().all()

    return [
        RiskEventSchema(
            id=r.id,
            title=r.title,
            category=r.category,
            severity=r.severity,
            status=r.status,
            probability_score=r.probability_score,
            impact_score=r.impact_score,
            composite_risk_score=r.composite_risk_score,
            supplier_id=r.supplier_id,
            product_id=r.product_id,
            description=r.description,
            root_cause_explanation=r.root_cause_explanation,
            affected_entities=r.affected_entities or {},
            detected_at=r.detected_at,
        )
        for r in risks
    ]


@router.get("/risks/summary", response_model=SupplyChainRiskSummarySchema, tags=["Risk Engine & Intelligence"])
async def get_risk_summary(db: AsyncSession = Depends(get_db)):
    """Get aggregated executive risk health, category breakdown, and highest-priority risks."""
    return await risk_engine.get_risk_summary(db)


@router.post("/risks/evaluate", response_model=RiskScanResponseSchema, tags=["Risk Engine & Intelligence"])
async def trigger_risk_evaluation(db: AsyncSession = Depends(get_db)):
    """Trigger on-demand multi-factor risk engine scan across all supplier, product, and logistics signals."""
    return await risk_engine.scan_and_evaluate_risks(db)
