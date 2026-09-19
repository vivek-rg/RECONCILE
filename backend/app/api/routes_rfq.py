"""RFQ and Quotation Management Routes for RECONCILE Enterprise."""

import uuid
import time
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.models.enterprise import (
    Component,
    RFQ,
    RFQRecipient,
    Quotation,
    SupplierProfile,
    SupplierCatalogItem,
    EnterprisePurchaseOrder,
    Organization,
)
from app.api.routes_auth import get_current_user, EnterpriseUser
from app.agents.agent_tools import (
    tool_broadcast_rfq,
    tool_run_sourcing_optimization,
    tool_write_audit_event,
)
from app.services.workflow_engine import WorkflowEngine, InvalidWorkflowTransitionError
from app.services.decision_ledger_service import DecisionLedgerService
from app.services.policy_as_code_engine import PolicyAsCodeEngine

router = APIRouter(prefix="/rfqs", tags=["RFQ & Quotation Center"])


class BroadcastRfqRequest(BaseModel):
    component_id: str
    target_quantity: float
    required_delivery_days: int = 7


class AwardQuoteRequest(BaseModel):
    quote_id: str


@router.post("/broadcast")
def broadcast_rfq(
    req: BroadcastRfqRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Buyer Agent broadcasts structured RFQ to authorized Seller Agents and returns normalized quotes."""
    user_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not user_org or user_org.type != "buyer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only buyer organizations can broadcast RFQs",
        )

    correlation_id = f"corr_rfq_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    res = tool_broadcast_rfq(
        db=db,
        buyer_org_id=str(current_user.organization_id),
        component_id=req.component_id,
        target_quantity=req.target_quantity,
        required_delivery_days=req.required_delivery_days,
        correlation_id=correlation_id,
    )
    return res


@router.get("")
def list_rfqs(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """List RFQs filtered by user organization (Buyer sees issued, Seller sees received)."""
    user_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not user_org:
        return []

    if user_org.type == "buyer":
        rfqs = db.query(RFQ).filter(RFQ.buyer_org_id == user_org.id).order_by(RFQ.created_at.desc()).all()
    else:
        # Seller: Find RFQs where recipient is this seller
        recips = db.query(RFQRecipient).filter(RFQRecipient.seller_org_id == user_org.id).all()
        rfq_ids = [r.rfq_id for r in recips]
        rfqs = db.query(RFQ).filter(RFQ.id.in_(rfq_ids)).order_by(RFQ.created_at.desc()).all() if rfq_ids else []

    results = []
    for r in rfqs:
        comp = db.query(Component).filter(Component.id == r.component_id).first()
        quotes_count = db.query(Quotation).filter(Quotation.rfq_id == r.id).count()
        results.append({
            "id": str(r.id),
            "rfq_number": r.rfq_number,
            "component_id": str(r.component_id),
            "component_name": comp.name if comp else "Component",
            "component_category": comp.category if comp else "",
            "target_quantity": r.target_quantity,
            "target_price": r.target_price,
            "status": r.status,
            "quotes_count": quotes_count,
            "required_delivery_date": r.required_delivery_date.isoformat(),
            "created_at": r.created_at.isoformat(),
        })

    return results


@router.get("/{rfq_id}/quotes")
def get_rfq_quotes(
    rfq_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Retrieve normalized quotations and comparison matrix for an RFQ with tenant isolation."""
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found")

    user_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not user_org:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied: User organization missing")

    if user_org.type == "buyer":
        # Buyer A cannot access Buyer B's RFQ quotes
        if str(rfq.buyer_org_id) != str(user_org.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: RFQ belongs to another buyer organization",
            )
        quotes = db.query(Quotation).filter(Quotation.rfq_id == rfq_id).all()
    else:
        # Seller: strictly restricted to own quotes. Competitor quotes are confidential!
        quotes = db.query(Quotation).filter(
            Quotation.rfq_id == rfq_id,
            Quotation.seller_org_id == user_org.id,
        ).all()

    comp = db.query(Component).filter(Component.id == rfq.component_id).first()

    matrix = []
    for q in quotes:
        supp = db.query(SupplierProfile).filter(SupplierProfile.id == q.supplier_profile_id).first()
        matrix.append({
            "id": str(q.id),
            "quote_number": q.quote_number,
            "seller_org_id": str(q.seller_org_id),
            "seller_name": supp.name if supp else "Supplier",
            "supplier_tier": supp.tier if supp else "Tier-1",
            "reliability_score": float(supp.reliability_score if supp else 0.95),
            "quality_rating": float(supp.quality_rating if supp else 95.0),
            "unit_price": q.unit_price,
            "total_price": q.total_price,
            "available_quantity": q.available_quantity,
            "lead_time_days": q.lead_time_days,
            "min_order_qty": q.min_order_qty,
            "logistics_cost": q.logistics_cost,
            "payment_terms": q.payment_terms,
            "validity_days": q.validity_days,
            "quality_compliance_cert": q.quality_compliance_cert,
            "status": q.status,
            "created_at": q.created_at.isoformat(),
        })

    # Sort matrix by unit price ascending
    matrix.sort(key=lambda x: x["unit_price"])

    return {
        "rfq_id": str(rfq.id),
        "rfq_number": rfq.rfq_number,
        "component_name": comp.name if comp else "Component",
        "target_quantity": rfq.target_quantity,
        "quotes": matrix,
    }


@router.post("/{rfq_id}/optimize")
def optimize_rfq(
    rfq_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Execute Google OR-Tools MILP solver across candidate quotations with buyer authorization."""
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found")

    user_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not user_org or user_org.type != "buyer" or str(rfq.buyer_org_id) != str(user_org.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only the issuing buyer organization can run optimization for this RFQ",
        )

    correlation_id = f"corr_opt_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    return tool_run_sourcing_optimization(db=db, rfq_id=rfq_id, correlation_id=correlation_id)


@router.post("/{rfq_id}/award")
def award_quote(
    rfq_id: str,
    req: AwardQuoteRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Award quote and generate draft Purchase Order with workflow validation, decision ledger, and audit trail."""
    user_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not user_org or user_org.type != "buyer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only buyer organizations can award quotations",
        )

    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found")

    if str(rfq.buyer_org_id) != str(user_org.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only the issuing buyer organization can award this RFQ",
        )

    try:
        uuid.UUID(str(req.quote_id))
    except (ValueError, AttributeError):
        raise HTTPException(status_code=404, detail="Quotation not found")

    quote = db.query(Quotation).filter(Quotation.id == req.quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="Quotation not found")

    # 1. State machine validation & execution via WorkflowEngine
    wf = WorkflowEngine(db=db)
    try:
        wf.transition_state(
            entity_type="rfq",
            entity_id=str(rfq.id),
            target_state="awarded",
            actor_id=str(current_user.id),
            actor_role=current_user.role,
            organization_id=str(rfq.buyer_org_id),
            reason=f"Awarded to quotation {quote.quote_number}",
        )
        wf.transition_state(
            entity_type="quotation",
            entity_id=str(quote.id),
            target_state="accepted",
            actor_id=str(current_user.id),
            actor_role=current_user.role,
            organization_id=str(quote.seller_org_id),
            reason=f"Accepted by buyer for PO generation",
        )
    except InvalidWorkflowTransitionError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))

    comp = db.query(Component).filter(Component.id == quote.component_id).first()
    po_num = f"PO-{comp.category[:3].upper() if comp and comp.category else 'GEN'}-{int(time.time()) % 100000:05d}"
    total_amt = round(quote.unit_price * quote.available_quantity, 2)

    po = EnterprisePurchaseOrder(
        po_number=po_num,
        buyer_org_id=rfq.buyer_org_id,
        seller_org_id=quote.seller_org_id,
        supplier_profile_id=quote.supplier_profile_id,
        rfq_id=rfq.id,
        quotation_id=quote.id,
        component_id=quote.component_id,
        quantity=quote.available_quantity,
        unit_price=quote.unit_price,
        total_amount=total_amt,
        lead_time_days=quote.lead_time_days,
        delivery_date=rfq.required_delivery_date,
        status="pending_approval",
        approval_status="pending",
        created_by=str(current_user.id),
    )
    db.add(po)
    db.commit()
    db.refresh(po)

    # 2. Automated Policy Evaluation
    policy_eval = PolicyAsCodeEngine(db=db).evaluate_transaction(
        org_id=str(rfq.buyer_org_id),
        transaction_type="purchase_order",
        transaction_data={
            "order_value": total_amt,
            "unit_price": quote.unit_price,
            "supplier_id": str(quote.supplier_profile_id),
        },
    )

    # 3. Compile candidates for Decision Ledger
    all_quotes = db.query(Quotation).filter(Quotation.rfq_id == rfq.id).all()
    candidate_suppliers = []
    rejected_candidates = []
    awarded_supp_name = "Selected Supplier"

    for q in all_quotes:
        supp = db.query(SupplierProfile).filter(SupplierProfile.id == q.supplier_profile_id).first()
        supp_name = supp.name if supp else "Supplier"
        entry = {
            "quote_id": str(q.id),
            "quote_number": q.quote_number,
            "supplier_id": str(q.supplier_profile_id),
            "supplier_name": supp_name,
            "unit_price": q.unit_price,
            "total_amount": round(q.unit_price * q.available_quantity, 2),
            "lead_time_days": q.lead_time_days,
        }
        candidate_suppliers.append(entry)
        if q.id == quote.id:
            awarded_supp_name = supp_name
        else:
            rejected_candidates.append({
                **entry,
                "reason": "Higher landed cost or lower multi-criteria scorecard ranking than awarded quotation",
            })

    # 4. Record Decision Ledger entry
    decision_record = DecisionLedgerService(db=db).record_decision(
        organization_id=str(rfq.buyer_org_id),
        entity_type="PurchaseOrder",
        entity_id=str(po.id),
        trigger=f"RFQ Award Decision for {comp.name if comp else 'Component'} ({rfq.rfq_number})",
        recommendation=f"Awarded to {awarded_supp_name} at ₹{quote.unit_price}/unit for {quote.available_quantity} units",
        candidate_suppliers=candidate_suppliers,
        rejected_candidates=rejected_candidates,
        constraints={
            "target_quantity": rfq.target_quantity,
            "required_delivery_date": rfq.required_delivery_date.isoformat(),
            "target_price": rfq.target_price,
        },
        policy_version=policy_eval.get("policy_version", "v1.4"),
        policy_result=policy_eval,
        optimization_model="Dynamic MCDA & Landed Cost Sieve",
        expected_financial_impact=total_amt,
        human_approval_requirement=(policy_eval.get("status") == "FLAG_FOR_REVIEW" or total_amt > 100000),
        approver=current_user.full_name,
        final_decision="AWARDED",
    )

    # 5. Audit Event
    tool_write_audit_event(
        db=db,
        actor=current_user.full_name,
        actor_type="user",
        action="AWARD_QUOTATION",
        entity_type="PurchaseOrder",
        entity_id=str(po.id),
        correlation_id=f"corr_award_{po.id[:8]}",
        org_id=str(current_user.organization_id),
        new_values={
            "po_number": po.po_number,
            "total_amount": po.total_amount,
            "quote_id": str(quote.id),
            "decision_id": decision_record.get("decision_id"),
        },
        reason="Awarded quote with state machine validation, decision ledger recording, and policy check",
    )

    return {
        "status": "awarded",
        "purchase_order_id": str(po.id),
        "po_number": po.po_number,
        "total_amount": po.total_amount,
        "approval_status": po.approval_status,
        "decision_id": decision_record.get("decision_id"),
    }
