from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.impact import ImpactAnalysis
from app.schemas.impact import (
    PriceShockAnalysisRequest,
    DisruptionAnalysisRequest,
    ConcentrationAnalysisRequest,
    DemandSurgeImpactRequest,
    ImpactAnalysisResultSchema,
)
from app.engines.impact.impact_engine import impact_engine

router = APIRouter()


@router.post("/impact/price-shock", response_model=ImpactAnalysisResultSchema, tags=["Impact Analysis & Blast Radius"])
async def analyze_price_shock_impact(
    request: PriceShockAnalysisRequest,
    db: AsyncSession = Depends(get_db),
):
    """Calculate financial blast-radius, affected purchase orders, and future cost increase for a supplier price shock."""
    try:
        return await impact_engine.analyze_price_shock(db, request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/impact/disruption", response_model=ImpactAnalysisResultSchema, tags=["Impact Analysis & Blast Radius"])
async def analyze_supplier_disruption_impact(
    request: DisruptionAnalysisRequest,
    db: AsyncSession = Depends(get_db),
):
    """Calculate inventory runway reduction, lost production capacity, and service level degradation from a supplier disruption."""
    try:
        return await impact_engine.analyze_supplier_disruption(db, request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/impact/demand-surge", response_model=ImpactAnalysisResultSchema, tags=["Impact Analysis & Blast Radius"])
async def analyze_demand_surge_impact(
    request: DemandSurgeImpactRequest,
    db: AsyncSession = Depends(get_db),
):
    """Calculate procurement outlay and capacity strain resulting from unexpected demand surges."""
    try:
        return await impact_engine.analyze_demand_surge(db, request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/impact/concentration", response_model=ImpactAnalysisResultSchema, tags=["Impact Analysis & Blast Radius"])
async def analyze_supplier_concentration_impact(
    request: ConcentrationAnalysisRequest,
    db: AsyncSession = Depends(get_db),
):
    """Calculate diversification requirements and spend rebalancing to reduce high supplier concentration."""
    try:
        return await impact_engine.analyze_concentration(db, request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/impact/history", response_model=List[ImpactAnalysisResultSchema], tags=["Impact Analysis & Blast Radius"])
async def get_impact_analysis_history(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve historical traceable impact analyses."""
    stmt = select(ImpactAnalysis).order_by(ImpactAnalysis.created_at.desc()).limit(limit)
    result = await db.execute(stmt)
    analyses = result.scalars().all()

    return [
        ImpactAnalysisResultSchema(
            analysis_id=a.id,
            trigger_event_type=a.trigger_event_type,
            trigger_reference_id=a.trigger_reference_id,
            supplier_code=a.trigger_reference_id if a.trigger_event_type in ["PRICE_SHOCK", "SUPPLIER_DISRUPTION", "SUPPLIER_CONCENTRATION"] else None,
            projected_additional_cost=a.projected_additional_cost,
            projected_cost_change_pct=a.projected_cost_change_pct,
            open_po_cost_delta_usd=a.impact_breakdown.get("open_po_cost_delta", 0.0),
            affected_purchase_orders_count=a.affected_purchase_orders_count,
            affected_products_count=a.affected_products_count,
            affected_suppliers_count=a.affected_suppliers_count,
            inventory_days_of_supply_delta=a.inventory_days_of_supply_delta,
            service_level_impact_pct=a.service_level_impact_pct,
            projected_lead_time_delay_days=a.projected_lead_time_delay_days,
            summary_narrative=a.summary_narrative,
            impact_breakdown=a.impact_breakdown or {},
            traceability_log=a.traceability_log or [],
            created_at=a.created_at,
        )
        for a in analyses
    ]


@router.get("/impact/{analysis_id}", response_model=ImpactAnalysisResultSchema, tags=["Impact Analysis & Blast Radius"])
async def get_impact_analysis_detail(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve detailed traceable impact calculation and breakdown log by ID."""
    stmt = select(ImpactAnalysis).where(ImpactAnalysis.id == analysis_id)
    result = await db.execute(stmt)
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Impact Analysis '{analysis_id}' not found.")

    return ImpactAnalysisResultSchema(
        analysis_id=analysis.id,
        trigger_event_type=analysis.trigger_event_type,
        trigger_reference_id=analysis.trigger_reference_id,
        supplier_code=analysis.trigger_reference_id,
        projected_additional_cost=analysis.projected_additional_cost,
        projected_cost_change_pct=analysis.projected_cost_change_pct,
        open_po_cost_delta_usd=analysis.impact_breakdown.get("open_po_cost_delta", 0.0),
        affected_purchase_orders_count=analysis.affected_purchase_orders_count,
        affected_products_count=analysis.affected_products_count,
        affected_suppliers_count=analysis.affected_suppliers_count,
        inventory_days_of_supply_delta=analysis.inventory_days_of_supply_delta,
        service_level_impact_pct=analysis.service_level_impact_pct,
        projected_lead_time_delay_days=analysis.projected_lead_time_delay_days,
        summary_narrative=analysis.summary_narrative,
        impact_breakdown=analysis.impact_breakdown or {},
        traceability_log=analysis.traceability_log or [],
        created_at=analysis.created_at,
    )
