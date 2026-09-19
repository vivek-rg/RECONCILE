"""FastAPI API endpoints for Decision Ledger and Explainability Timeline."""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.services.decision_ledger_service import DecisionLedgerService
from app.api.routes_auth import get_current_user_context

router = APIRouter()


@router.get("/decision-ledger/list")
def list_decisions(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Lists immutable procurement decision records for the organization."""
    org_id = user_context["organization_id"]
    service = DecisionLedgerService(db)
    return service.list_decisions(organization_id=org_id, limit=limit)


@router.get("/decision-ledger/{decision_id}")
def get_decision_detail(
    decision_id: str,
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Retrieves full details of a procurement decision."""
    service = DecisionLedgerService(db)
    decision = service.get_decision(decision_id)
    if not decision:
        raise HTTPException(status_code=404, detail="Decision record not found.")
    return decision


@router.get("/decision-ledger/{decision_id}/timeline")
def get_decision_explainability_timeline(
    decision_id: str,
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Returns 'Why did Reconcile make this decision?' explainable chronological timeline."""
    service = DecisionLedgerService(db)
    timeline = service.get_decision_timeline(decision_id)
    if not timeline:
        raise HTTPException(status_code=404, detail="Decision timeline not found.")
    return timeline


@router.get("/decision-ledger/{decision_id}/trade-offs")
def get_decision_trade_offs(
    decision_id: str,
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Retrieves trade-off matrix comparing selected candidate against rejected candidates."""
    service = DecisionLedgerService(db)
    return service.get_trade_off_analysis(decision_id)
