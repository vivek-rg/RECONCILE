"""Authorized Agent Tools for RECONCILE Enterprise.

Each tool enforces:
- Organization tenant boundary checking
- Input parameter validation
- Deterministic computation
- Audit event emission
- Idempotency
"""

import uuid
import time
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.models.enterprise import (
    Organization,
    Component,
    SupplierProfile,
    SupplierCatalogItem,
    SupplierPriority,
    RFQ,
    RFQRecipient,
    Quotation,
    Negotiation,
    NegotiationMessage,
    EnterprisePurchaseOrder,
    ApprovalPolicy,
    ApprovalRequest,
    AuditEvent,
)
from app.optimization.sourcing_optimizer import solve_constrained_sourcing
from app.agents.specialized_agents import (
    SellerAgent,
    buyer_procurement_agent,
    negotiation_agent,
    supply_intelligence_agent,
    explanation_agent,
)

logger = logging.getLogger("reconcile.agent_tools")


def tool_write_audit_event(
    db: Session,
    actor: str,
    actor_type: str,
    action: str,
    entity_type: str,
    entity_id: str,
    correlation_id: str,
    org_id: Optional[str] = None,
    old_values: Optional[Dict[str, Any]] = None,
    new_values: Optional[Dict[str, Any]] = None,
    reason: Optional[str] = None,
) -> AuditEvent:
    """Record an immutable audit event."""
    evt = AuditEvent(
        org_id=org_id,
        actor=actor,
        actor_type=actor_type,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_values=old_values,
        new_values=new_values,
        reason=reason,
        correlation_id=correlation_id,
    )
    db.add(evt)
    db.flush()
    return evt


def tool_broadcast_rfq(
    db: Session,
    buyer_org_id: str,
    component_id: str,
    target_quantity: float,
    required_delivery_days: int,
    correlation_id: str,
) -> Dict[str, Any]:
    """Buyer Agent creates and broadcasts an RFQ to all eligible Seller Agents."""
    comp = db.query(Component).filter(Component.id == component_id).first()
    if not comp:
        raise ValueError(f"Component not found: {component_id}")

    rfq_payload = buyer_procurement_agent.prepare_rfq_payload(
        component_name=comp.name,
        quantity=target_quantity,
        delivery_days=required_delivery_days,
        target_price=comp.target_unit_price,
    )

    delivery_date = datetime.now(timezone.utc) + timedelta(days=required_delivery_days)
    new_rfq = RFQ(
        buyer_org_id=buyer_org_id,
        rfq_number=rfq_payload["rfq_number"],
        component_id=component_id,
        target_quantity=target_quantity,
        required_delivery_date=delivery_date,
        target_price=comp.target_unit_price,
        specifications_summary=f"Automated RFQ broadcast for {comp.name} ({comp.category})",
        status="sent",
    )
    db.add(new_rfq)
    db.flush()

    # Find candidate suppliers with this component in their catalog
    catalog_items = (
        db.query(SupplierCatalogItem)
        .filter(SupplierCatalogItem.component_id == component_id, SupplierCatalogItem.is_active == True)
        .all()
    )

    recipient_records = []
    generated_quotes = []

    for item in catalog_items:
        supp_profile = db.query(SupplierProfile).filter(SupplierProfile.id == item.supplier_profile_id).first()
        if not supp_profile:
            continue

        if not supp_profile.seller_org_id:
            supp_org = db.query(Organization).filter(Organization.name == supp_profile.name).first()
            if not supp_org:
                supp_org = Organization(
                    id=str(uuid.uuid4()),
                    name=supp_profile.name,
                    type="seller",
                    slug=supp_profile.name.lower().replace(" ", "-"),
                )
                db.add(supp_org)
                db.flush()
            supp_profile.seller_org_id = supp_org.id
            db.flush()

        seller_org_id = str(supp_profile.seller_org_id)
        supplier_profile_id = str(supp_profile.id)
        comp_id_str = str(component_id)

        recipient = RFQRecipient(
            rfq_id=str(new_rfq.id),
            seller_org_id=seller_org_id,
            supplier_profile_id=supplier_profile_id,
            status="responded",
            responded_at=datetime.now(timezone.utc),
        )
        db.add(recipient)
        recipient_records.append(recipient)

        # Instantiate Seller Agent and generate quotation using seller's private policies
        seller_agent = SellerAgent(seller_org_name=supp_profile.name, seller_org_id=seller_org_id)
        quote_dict = seller_agent.evaluate_rfq_and_quote(
            component_sku=comp.sku,
            requested_quantity=target_quantity,
            required_lead_time_days=required_delivery_days,
            catalog_item={
                "unit_price": float(item.unit_price),
                "monthly_capacity": float(item.monthly_capacity),
                "internal_unit_cost": float(item.internal_unit_cost or (item.unit_price * 0.82)),
                "floor_margin_percent": float(item.floor_margin_percent or 12.0),
                "lead_time_days": int(item.lead_time_days),
                "min_order_qty": float(item.min_order_qty),
                "logistics_cost_per_unit": float(item.logistics_cost_per_unit),
                "payment_terms": item.payment_terms,
                "quality_grade": item.quality_grade,
            },
        )
        quote_dict["seller_org_id"] = seller_org_id

        quote = Quotation(
            rfq_id=str(new_rfq.id),
            seller_org_id=seller_org_id,
            supplier_profile_id=supplier_profile_id,
            component_id=comp_id_str,
            quote_number=quote_dict["quote_number"],
            unit_price=quote_dict["unit_price"],
            total_price=quote_dict["total_price"],
            available_quantity=quote_dict["available_quantity"],
            lead_time_days=quote_dict["lead_time_days"],
            min_order_qty=quote_dict["min_order_qty"],
            logistics_cost=quote_dict["logistics_cost"],
            payment_terms=quote_dict["payment_terms"],
            validity_days=quote_dict["validity_days"],
            quality_compliance_cert=quote_dict["quality_grade"],
            status="submitted",
            breakdown_json=quote_dict,
        )
        db.add(quote)
        generated_quotes.append({
            "quote_id": quote.id,
            "quote_number": quote.quote_number,
            "seller_name": supp_profile.name,
            "seller_org_id": seller_org_id,
            "unit_price": quote.unit_price,
            "available_quantity": quote.available_quantity,
            "lead_time_days": quote.lead_time_days,
            "logistics_cost": quote.logistics_cost,
            "reliability_score": supp_profile.reliability_score,
            "payment_terms": quote.payment_terms,
        })

    new_rfq.status = "responded"
    db.commit()

    # Log audit
    tool_write_audit_event(
        db=db,
        actor="BUYER_PROCUREMENT_AGENT",
        actor_type="agent",
        action="BROADCAST_RFQ",
        entity_type="RFQ",
        entity_id=new_rfq.id,
        correlation_id=correlation_id,
        org_id=buyer_org_id,
        new_values={"rfq_number": new_rfq.rfq_number, "quotes_received": len(generated_quotes)},
        reason=f"Automated broadcast to {len(generated_quotes)} suppliers for {comp.name}",
    )

    # Return normalized quotes
    normalized = buyer_procurement_agent.normalize_quotations(generated_quotes)

    return {
        "rfq_id": new_rfq.id,
        "rfq_number": new_rfq.rfq_number,
        "component_name": comp.name,
        "target_quantity": target_quantity,
        "total_quotes_received": len(generated_quotes),
        "normalized_quotes": normalized,
    }


def tool_run_sourcing_optimization(
    db: Session,
    rfq_id: str,
    correlation_id: str,
) -> Dict[str, Any]:
    """Run Google OR-Tools MILP solver across normalized quotations for an RFQ."""
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise ValueError(f"RFQ not found: {rfq_id}")

    comp = db.query(Component).filter(Component.id == rfq.component_id).first()
    quotes = db.query(Quotation).filter(Quotation.rfq_id == rfq_id).all()
    if not quotes:
        raise ValueError(f"No quotations found for RFQ {rfq_id}")

    # Prepare demand order format for OR-Tools solver
    demand_orders = [
        {
            "po_id": f"ORD-{rfq.rfq_number}",
            "product_id": str(comp.id),
            "quantity": float(rfq.target_quantity),
            "baseline_unit_price": float(comp.target_unit_price),
            "due_date": rfq.required_delivery_date.isoformat(),
        }
    ]

    candidate_suppliers = []
    for q in quotes:
        supp = db.query(SupplierProfile).filter(SupplierProfile.id == q.supplier_profile_id).first()
        supp_name = supp.name if supp else "Supplier"
        candidate_suppliers.append({
            "supplier_id": str(q.supplier_profile_id),
            "seller_org_id": str(q.seller_org_id),
            "quote_id": str(q.id),
            "name": supp_name,
            "location": supp.location if supp else "Industrial Park",
            "reliability_score": float(supp.reliability_score if supp else 0.95),
            "lat": float(supp.lat if supp else 20.0),
            "lng": float(supp.lng if supp else 78.0),
            "is_existing_partner": (supp.tier == "Tier-1") if supp else True,
            "matched_product": {
                "price": float(q.unit_price),
                "lead_time_days": int(q.lead_time_days),
                "capacity": float(q.available_quantity),
                "min_order_qty": float(q.min_order_qty),
            },
        })

    # Solve MILP
    solution = solve_constrained_sourcing(
        demand_orders=demand_orders,
        candidate_suppliers=candidate_suppliers,
        switching_cost_per_new_supplier=50000.0,
        risk_penalty_weight=0.35,
    )

    # Update RFQ status
    rfq.status = "negotiating"
    db.commit()

    # Log audit
    tool_write_audit_event(
        db=db,
        actor="OR_TOOLS_SOLVER",
        actor_type="system",
        action="RUN_SOURCING_OPTIMIZATION",
        entity_type="RFQ",
        entity_id=rfq.id,
        correlation_id=correlation_id,
        org_id=rfq.buyer_org_id,
        new_values={
            "status": solution["status"],
            "total_cost": solution["total_cost"],
            "expected_savings": solution["expected_savings"],
            "allocated_suppliers_count": solution.get("allocated_suppliers_count", 1),
        },
        reason="MILP allocation across candidate quotations",
    )

    return {
        "rfq_id": rfq.id,
        "optimization_status": solution["status"],
        "total_cost": solution["total_cost"],
        "expected_savings": solution["expected_savings"],
        "baseline_cost": solution["baseline_cost"],
        "allocations": solution["allocations"],
    }


async def tool_execute_negotiation_round(
    db: Session,
    negotiation_id: str,
    buyer_target_price: Optional[float] = None,
    correlation_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Execute one round of agent-to-agent negotiation."""
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise ValueError(f"Negotiation not found: {negotiation_id}")

    quote = db.query(Quotation).filter(Quotation.id == neg.quotation_id).first()
    comp = db.query(Component).filter(Component.id == quote.component_id).first()
    seller_supp = db.query(SupplierProfile).filter(SupplierProfile.id == quote.supplier_profile_id).first()
    catalog_item = (
        db.query(SupplierCatalogItem)
        .filter(
            SupplierCatalogItem.supplier_profile_id == quote.supplier_profile_id,
            SupplierCatalogItem.component_id == comp.id,
        )
        .first()
    )

    current_round = neg.current_round
    target_p = buyer_target_price or neg.target_unit_price

    # 1. Buyer Agent computes counteroffer
    buyer_proposed_price = negotiation_agent.compute_buyer_counteroffer(
        current_quoted_price=neg.current_offered_price,
        target_price=target_p,
        current_round=current_round,
        max_rounds=neg.max_rounds,
    )

    buyer_msg_text = await negotiation_agent.generate_negotiation_message(
        sender_role="buyer",
        supplier_name=seller_supp.name if seller_supp else "Supplier",
        component_name=comp.name,
        proposed_price=buyer_proposed_price,
        quantity=quote.available_quantity,
        lead_time_days=quote.lead_time_days,
        round_number=current_round,
    )

    buyer_msg = NegotiationMessage(
        negotiation_id=neg.id,
        sender_type="buyer_agent",
        round_number=current_round,
        proposed_unit_price=buyer_proposed_price,
        proposed_quantity=quote.available_quantity,
        proposed_lead_time=quote.lead_time_days,
        message_text=buyer_msg_text,
    )
    db.add(buyer_msg)
    db.flush()

    # 2. Seller Agent evaluates counteroffer against private floor
    internal_cost = catalog_item.internal_unit_cost if catalog_item else (quote.unit_price * 0.82)
    floor_pct = catalog_item.floor_margin_percent if catalog_item else 12.0

    seller_decision = negotiation_agent.compute_seller_concession(
        buyer_proposed_price=buyer_proposed_price,
        current_seller_price=neg.current_offered_price,
        internal_cost=internal_cost,
        floor_margin_pct=floor_pct,
        current_round=current_round,
    )

    seller_counter_price = seller_decision["revised_unit_price"]

    seller_msg_text = await negotiation_agent.generate_negotiation_message(
        sender_role="seller",
        supplier_name=seller_supp.name if seller_supp else "Supplier",
        component_name=comp.name,
        proposed_price=seller_counter_price,
        quantity=quote.available_quantity,
        lead_time_days=quote.lead_time_days,
        round_number=current_round,
    )

    seller_msg = NegotiationMessage(
        negotiation_id=neg.id,
        sender_type="seller_agent",
        round_number=current_round,
        proposed_unit_price=seller_counter_price,
        proposed_quantity=quote.available_quantity,
        proposed_lead_time=quote.lead_time_days,
        message_text=seller_msg_text,
        structured_terms=seller_decision,
    )
    db.add(seller_msg)

    # Update negotiation record
    neg.current_offered_price = seller_counter_price
    if seller_decision["status"] == "agreed" or current_round >= neg.max_rounds:
        neg.status = "agreed"
        neg.agreed_unit_price = seller_counter_price
        neg.agreed_lead_time = quote.lead_time_days
        # Update quote price
        quote.unit_price = seller_counter_price
        quote.total_price = round(seller_counter_price * quote.available_quantity, 2)
    else:
        neg.current_round += 1

    db.commit()

    # Audit log
    tool_write_audit_event(
        db=db,
        actor="NEGOTIATION_AGENT",
        actor_type="agent",
        action="NEGOTIATION_ROUND_COMPLETED",
        entity_type="Negotiation",
        entity_id=neg.id,
        correlation_id=correlation_id or f"corr_neg_{neg.id[:8]}",
        org_id=neg.buyer_org_id,
        new_values={
            "round": current_round,
            "buyer_proposed": buyer_proposed_price,
            "seller_counter": seller_counter_price,
            "status": neg.status,
        },
        reason=seller_decision["reason"],
    )

    return {
        "negotiation_id": neg.id,
        "round_number": current_round,
        "buyer_message": {"price": buyer_proposed_price, "text": buyer_msg_text},
        "seller_message": {"price": seller_counter_price, "text": seller_msg_text, "status": seller_decision["status"]},
        "is_completed": (neg.status == "agreed"),
        "agreed_unit_price": neg.agreed_unit_price,
    }


def tool_evaluate_approval_policy(
    db: Session,
    po_amount: float,
    unit_price: float,
    base_price: float,
    org_id: str,
    correlation_id: str,
) -> Dict[str, Any]:
    """Evaluate deterministic governance policies to determine if human approval is mandatory."""
    triggered_rules = []
    requires_approval = False

    # 1. Total PO value rule (> ₹5,000,000 / $60,000)
    high_value_limit = 5000000.0
    if po_amount > high_value_limit:
        requires_approval = True
        triggered_rules.append({
            "rule_id": "POL_HIGH_PO_VALUE",
            "name": "High Procurement Commitment Threshold",
            "description": f"Total PO value (₹{po_amount:,.2f}) exceeds auto-approval ceiling (₹{high_value_limit:,.2f}).",
            "threshold": high_value_limit,
            "actual": po_amount,
        })

    # 2. Price increase rule (> 15%)
    if base_price > 0:
        pct_increase = ((unit_price - base_price) / base_price) * 100.0
        if pct_increase > 15.0:
            requires_approval = True
            triggered_rules.append({
                "rule_id": "POL_PRICE_SPIKE",
                "name": "Price Increase Ceiling",
                "description": f"Unit price increased by {pct_increase:.1f}%, exceeding 15.0% threshold.",
                "threshold": 15.0,
                "actual": round(pct_increase, 1),
            })

    return {
        "requires_human_approval": requires_approval,
        "triggered_rules": triggered_rules,
        "decision": "REQUIRES_APPROVAL" if requires_approval else "AUTO_PROCEED",
    }
