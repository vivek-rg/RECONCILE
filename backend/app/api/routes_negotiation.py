"""Agent-to-Agent Autonomous Commercial Negotiation Routes for RECONCILE Enterprise."""

import uuid
import time
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.models.enterprise import (
    RFQ,
    Quotation,
    Negotiation,
    NegotiationMessage,
    Component,
    SupplierProfile,
    Organization,
)
from app.api.routes_auth import get_current_user, EnterpriseUser
from app.agents.agent_tools import (
    tool_execute_negotiation_round,
    tool_write_audit_event,
)

router = APIRouter(prefix="/negotiations", tags=["Agent-to-Agent Negotiation Center"])


class InitiateNegotiationRequest(BaseModel):
    quote_id: str
    target_unit_price: float
    max_rounds: int = 4


class ExecuteRoundRequest(BaseModel):
    buyer_target_price: Optional[float] = None
    custom_message: Optional[str] = None


@router.post("/initiate")
async def initiate_negotiation(
    req: InitiateNegotiationRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Start an autonomous negotiation session between Buyer Agent and Seller Agent."""
    quote = db.query(Quotation).filter(Quotation.id == req.quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="Quotation not found")

    rfq = db.query(RFQ).filter(RFQ.id == quote.rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found")

    user_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not user_org or user_org.type != "buyer" or rfq.buyer_org_id != user_org.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only the issuing buyer organization can initiate negotiation for this RFQ",
        )

    # Check if existing negotiation exists
    existing = db.query(Negotiation).filter(Negotiation.quotation_id == quote.id).first()
    if existing:
        return {"negotiation_id": str(existing.id), "status": existing.status, "current_round": existing.current_round}

    neg = Negotiation(
        rfq_id=rfq.id,
        quotation_id=quote.id,
        buyer_org_id=rfq.buyer_org_id,
        seller_org_id=quote.seller_org_id,
        status="active",
        max_rounds=req.max_rounds,
        current_round=1,
        target_unit_price=req.target_unit_price,
        initial_quoted_price=quote.unit_price,
        current_offered_price=quote.unit_price,
    )
    db.add(neg)
    db.commit()

    correlation_id = f"corr_neg_init_{neg.id[:8]}"
    tool_write_audit_event(
        db=db,
        actor="BUYER_PROCUREMENT_AGENT",
        actor_type="agent",
        action="INITIATE_NEGOTIATION",
        entity_type="Negotiation",
        entity_id=str(neg.id),
        correlation_id=correlation_id,
        org_id=str(current_user.organization_id),
        new_values={
            "initial_price": quote.unit_price,
            "target_price": req.target_unit_price,
            "max_rounds": req.max_rounds,
        },
        reason=f"Initiated commercial counteroffer rounds for {quote.quote_number}",
    )

    # Immediately execute Round 1
    round_result = await tool_execute_negotiation_round(
        db=db,
        negotiation_id=str(neg.id),
        buyer_target_price=req.target_unit_price,
        correlation_id=correlation_id,
    )

    return {
        "negotiation_id": str(neg.id),
        "status": neg.status,
        "round_1_result": round_result,
    }


@router.get("")
def list_negotiations(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """List negotiations for current tenant organization."""
    user_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not user_org:
        return []

    if user_org.type == "buyer":
        negs = db.query(Negotiation).filter(Negotiation.buyer_org_id == user_org.id).order_by(Negotiation.created_at.desc()).all()
    else:
        negs = db.query(Negotiation).filter(Negotiation.seller_org_id == user_org.id).order_by(Negotiation.created_at.desc()).all()

    results = []
    for n in negs:
        quote = db.query(Quotation).filter(Quotation.id == n.quotation_id).first()
        comp = db.query(Component).filter(Component.id == quote.component_id).first() if quote else None
        supp = db.query(SupplierProfile).filter(SupplierProfile.id == quote.supplier_profile_id).first() if quote else None
        results.append({
            "id": str(n.id),
            "rfq_id": str(n.rfq_id),
            "quote_id": str(n.quotation_id),
            "component_name": comp.name if comp else "Component",
            "supplier_name": supp.name if supp else "Supplier",
            "status": n.status,
            "current_round": n.current_round,
            "max_rounds": n.max_rounds,
            "initial_quoted_price": n.initial_quoted_price,
            "current_offered_price": n.current_offered_price,
            "target_unit_price": n.target_unit_price,
            "agreed_unit_price": n.agreed_unit_price,
            "created_at": n.created_at.isoformat(),
        })

    return results


@router.get("/{negotiation_id}")
def get_negotiation_detail(
    negotiation_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Get full round-by-round exchange history for a negotiation."""
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org_id = current_user.organization_id
    if user_org_id != neg.buyer_org_id and user_org_id != neg.seller_org_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You are not an authorized party to this negotiation",
        )

    quote = db.query(Quotation).filter(Quotation.id == neg.quotation_id).first()
    comp = db.query(Component).filter(Component.id == quote.component_id).first() if quote else None
    supp = db.query(SupplierProfile).filter(SupplierProfile.id == quote.supplier_profile_id).first() if quote else None

    messages = (
        db.query(NegotiationMessage)
        .filter(NegotiationMessage.negotiation_id == neg.id)
        .order_by(NegotiationMessage.round_number.asc(), NegotiationMessage.created_at.asc())
        .all()
    )

    history = [
        {
            "id": str(m.id),
            "sender_type": m.sender_type,
            "round_number": m.round_number,
            "proposed_unit_price": m.proposed_unit_price,
            "proposed_lead_time": m.proposed_lead_time,
            "message_text": m.message_text,
            "structured_terms": m.structured_terms,
            "created_at": m.created_at.isoformat(),
        }
        for m in messages
    ]

    return {
        "id": str(neg.id),
        "status": neg.status,
        "component_name": comp.name if comp else "Component",
        "supplier_name": supp.name if supp else "Supplier",
        "initial_quoted_price": neg.initial_quoted_price,
        "current_offered_price": neg.current_offered_price,
        "target_unit_price": neg.target_unit_price,
        "agreed_unit_price": neg.agreed_unit_price,
        "current_round": neg.current_round,
        "max_rounds": neg.max_rounds,
        "history": history,
    }


@router.post("/{negotiation_id}/round")
async def execute_round(
    negotiation_id: str,
    req: ExecuteRoundRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Advance to the next negotiation round with tenant validation."""
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org_id = current_user.organization_id
    if user_org_id != neg.buyer_org_id and user_org_id != neg.seller_org_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You are not an authorized party to this negotiation",
        )

    correlation_id = f"corr_neg_round_{negotiation_id[:8]}"
    return await tool_execute_negotiation_round(
        db=db,
        negotiation_id=negotiation_id,
        buyer_target_price=req.buyer_target_price,
        correlation_id=correlation_id,
    )


@router.post("/{negotiation_id}/accept")
def accept_negotiation(
    negotiation_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Explicitly accept current counteroffer terms with buyer party validation."""
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not user_org or user_org.type != "buyer" or neg.buyer_org_id != user_org.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only the buyer party can accept negotiation terms",
        )

    neg.status = "agreed"
    neg.agreed_unit_price = neg.current_offered_price

    quote = db.query(Quotation).filter(Quotation.id == neg.quotation_id).first()
    if quote:
        quote.unit_price = neg.current_offered_price
        quote.total_price = round(neg.current_offered_price * quote.available_quantity, 2)
        quote.status = "negotiating"

    db.commit()

    tool_write_audit_event(
        db=db,
        actor=current_user.full_name,
        actor_type="user",
        action="ACCEPT_NEGOTIATION_TERMS",
        entity_type="Negotiation",
        entity_id=str(neg.id),
        correlation_id=f"corr_accept_{neg.id[:8]}",
        org_id=str(current_user.organization_id),
        new_values={"agreed_unit_price": neg.agreed_unit_price},
        reason="Human buyer accepted negotiated terms",
    )

    return {"status": "agreed", "agreed_unit_price": neg.agreed_unit_price}
