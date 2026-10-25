"""FastAPI routes for Risk Scoring, Impact Analysis, and Z-Score Anomaly Checking."""

from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import SessionLocal
from app.intelligence.risk_engine import evaluate_event_risk, compute_compound_risk_score
from app.intelligence.impact_analysis import analyze_disruption_impact
from app.intelligence.anomaly_check import check_supplier_product_anomaly
from app.models.disruption_event import DisruptionEvent

router = APIRouter()


class ImpactRequest(BaseModel):
    event_id: str


class AnomalyCheckRequest(BaseModel):
    supplier_id: str
    product_id: str
    new_price: Optional[float] = None
    new_lead_time_days: Optional[int] = None


@router.post("/intelligence/impact")
async def get_event_impact(payload: ImpactRequest):
    """Calculate Value-at-Risk, stockout runway, and event priority score."""
    sync_db = SessionLocal()
    try:
        impact = analyze_disruption_impact(payload.event_id, sync_db)
        return impact
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        sync_db.close()


@router.post("/intelligence/anomaly-check")
async def evaluate_anomaly(payload: AnomalyCheckRequest):
    """Perform statistical z-score check for quote price or lead time against supplier history."""
    sync_db = SessionLocal()
    try:
        res = check_supplier_product_anomaly(
            supplier_id=payload.supplier_id,
            product_id=payload.product_id,
            new_price=payload.new_price,
            new_lead_time_days=payload.new_lead_time_days,
            db=sync_db
        )
        return res
    finally:
        sync_db.close()
