"""FastAPI API endpoints for Multi-Tier Procurement Risk Graph."""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.services.risk_graph_engine import RiskGraphEngine
from app.api.routes_auth import get_current_user_context

router = APIRouter()


class SupplierDisruptionSimulationRequest(BaseModel):
    supplier_id: str = Field(..., description="Target supplier ID to simulate failure for")


@router.get("/risk-graph/topology")
def get_risk_graph_topology(
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Returns complete multi-tier dependency graph: Supplier -> Component -> PO -> Production Line -> Customer Order."""
    engine = RiskGraphEngine(db)
    org_id = user_context["organization_id"]
    return engine.build_dependency_graph(organization_id=org_id)


@router.post("/risk-graph/simulate-disruption")
def simulate_supplier_disruption(
    payload: SupplierDisruptionSimulationRequest,
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Answers: 'What happens if Supplier X becomes unavailable?' with deterministic blast radius calculations."""
    engine = RiskGraphEngine(db)
    org_id = user_context["organization_id"]
    result = engine.simulate_supplier_disruption(supplier_id=payload.supplier_id, organization_id=org_id)
    if not result:
        raise HTTPException(status_code=404, detail="Supplier not found in network.")
    return result
