"""FastAPI API endpoints for 4-Way Commercial Financial Reconciliation."""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.services.financial_reconciliation_service import FinancialReconciliationService
from app.api.routes_auth import get_current_user_context

router = APIRouter()


class ReconciliationExecutionRequest(BaseModel):
    invoice_number: str
    actual_invoiced_amount: float
    quotation_id: Optional[str] = None
    purchase_order_id: Optional[str] = None
    shipment_id: Optional[str] = None
    actual_quantity_received: Optional[float] = None
    actual_freight_billed: Optional[float] = None
    actual_tax_billed: Optional[float] = None


@router.post("/reconciliation/execute")
def execute_reconciliation(
    payload: ReconciliationExecutionRequest,
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Executes a 4-way match variance analysis and persists an immutable reconciliation record."""
    service = FinancialReconciliationService(db)
    org_id = user_context["organization_id"]

    return service.perform_reconciliation(
        organization_id=org_id,
        invoice_number=payload.invoice_number,
        actual_invoiced_amount=payload.actual_invoiced_amount,
        quotation_id=payload.quotation_id,
        purchase_order_id=payload.purchase_order_id,
        shipment_id=payload.shipment_id,
        actual_quantity_received=payload.actual_quantity_received,
        actual_freight_billed=payload.actual_freight_billed,
        actual_tax_billed=payload.actual_tax_billed,
    )


@router.get("/reconciliation/list")
def list_reconciliations(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Lists commercial reconciliation records with variances and cleared status."""
    service = FinancialReconciliationService(db)
    org_id = user_context["organization_id"]
    return service.list_reconciliations(organization_id=org_id, limit=limit)
