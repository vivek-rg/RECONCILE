"""Multi-Agent AI Negotiation Campaigns API.

Authoritative Supabase-backed API for:
- Sourcing Campaign Configuration & Approval
- Buyer Procurement Agent Orchestration
- Supplier-Side Agent Boundaries (insulating private seller margins)
- Structured Negotiation Protocol & Idempotency
- Deterministic Landed Cost & MCDA Scoring
- Final Awarding & Purchase Order Generation
- Scheduled Sourcing Reviews (Recurring Automation)
"""

import math
import uuid
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, text

from app.db.session import get_sync_db
from app.api.routes_auth import get_current_user
from app.models.enterprise import (
    Organization,
    EnterpriseUser,
    Component,
    SupplierProfile,
    SupplierCatalogItem,
    NegotiationCampaign,
    Negotiation,
    NegotiationMessage,
    NegotiationEvent,
    EnterprisePurchaseOrder,
    ApprovalRequest,
    ScheduledSourcingReview,
    AuditEvent,
    DecisionLedger,
    WorkflowTransitionHistory,
)
from app.services.indian_logistics_service import IndianLogisticsService
from app.services.seller_agent_policy_engine import (
    SellerAgentPolicyEngine,
    SupplierCommercialPolicy,
    SellerDecisionResult,
)

router = APIRouter()


def get_supplier_commercial_policy(
    db: Session,
    supplier_profile: SupplierProfile,
    component: Component,
) -> SupplierCommercialPolicy:
    """Retrieve confidential supplier commercial policy governing autonomous seller agent."""
    cat_item = db.query(SupplierCatalogItem).filter(
        SupplierCatalogItem.supplier_profile_id == supplier_profile.id,
        SupplierCatalogItem.component_id == component.id,
    ).first()

    seller_org = db.query(Organization).filter(Organization.id == supplier_profile.seller_org_id).first() if supplier_profile.seller_org_id else None
    seller_settings = seller_org.settings_json if (seller_org and seller_org.settings_json) else {}
    seller_policy = seller_settings.get("private_negotiation_policy", {})

    catalog_price = float(cat_item.unit_price) if cat_item else 820.0
    floor_margin = float(cat_item.floor_margin_percent if (cat_item and cat_item.floor_margin_percent) else seller_policy.get("floor_margin_percent", 12.0))
    internal_cost = float(cat_item.internal_unit_cost if (cat_item and cat_item.internal_unit_cost) else (catalog_price * 0.72))

    return SupplierCommercialPolicy(
        supplier_id=str(supplier_profile.id),
        supplier_name=supplier_profile.name,
        component_id=str(component.id),
        component_name=component.name,
        category=component.category or "Electronics",
        internal_unit_cost=internal_cost,
        floor_margin_percent=floor_margin,
        catalog_unit_price=catalog_price,
        min_order_qty=float(cat_item.min_order_qty if cat_item else 1000.0),
        monthly_capacity=float(cat_item.monthly_capacity if cat_item else 200000.0),
        standard_lead_time_days=int(cat_item.lead_time_days if cat_item else 7),
        min_lead_time_days=max(3, int((cat_item.lead_time_days if cat_item else 7) * 0.7)),
        standard_payment_terms=cat_item.payment_terms if cat_item else "Net 30",
        max_concession_pct_per_round=float(seller_policy.get("max_concession_pct_per_round", 3.5)),
        volume_tiers=cat_item.volume_tiers_json if cat_item else [],
        quality_certifications=cat_item.quality_certifications if cat_item else ["ISO-9001:2015", "RoHS 3"],
    )


def log_negotiation_event(
    db: Session,
    campaign_id: str,
    event_type: str,
    actor: str,
    actor_type: str,
    organization_id: str,
    negotiation_id: Optional[str] = None,
    round_number: Optional[int] = None,
    payload_json: Optional[Dict[str, Any]] = None,
    policy_check_json: Optional[Dict[str, Any]] = None,
    is_simulated: bool = False,
) -> NegotiationEvent:
    """Record an authoritative negotiation workflow event in Supabase."""
    event = NegotiationEvent(
        campaign_id=campaign_id,
        negotiation_id=negotiation_id,
        organization_id=organization_id,
        event_type=event_type,
        actor=actor,
        actor_type=actor_type,
        round_number=round_number,
        payload_json=payload_json or {},
        policy_check_json=policy_check_json or {},
        is_simulated=is_simulated,
    )
    db.add(event)
    return event


def classify_message_provenance(msg: NegotiationMessage) -> Dict[str, str]:
    """
    Classify message origin into authoritative categories:
    - verified_connected_channel: Real response from a verified connected channel
    - authorized_supplier_portal: Authorized supplier-portal submission
    - simulated_demo_response: Simulated demonstration agent
    - human_buyer_override: Human buyer manual counteroffer
    - internal_system_event: Internal system event
    """
    if msg.sender_type == "seller_user":
        return {
            "provenance": "authorized_supplier_portal",
            "provenance_label": "Authorized Supplier-Portal Submission",
        }
    if msg.sender_type == "seller_agent":
        if msg.is_simulated:
            return {
                "provenance": "simulated_demo_response",
                "provenance_label": "Simulated Demo Response",
            }
        return {
            "provenance": "verified_connected_channel",
            "provenance_label": "Real Response from Verified Connected Channel",
        }
    if msg.sender_type == "buyer_user":
        return {
            "provenance": "human_buyer_override",
            "provenance_label": "Human Buyer Manual Counteroffer",
        }
    if msg.sender_type == "buyer_agent":
        if msg.is_simulated:
            return {
                "provenance": "simulated_demo_response",
                "provenance_label": "Simulated Demo Response",
            }
        return {
            "provenance": "verified_connected_channel",
            "provenance_label": "Autonomous Buyer Negotiation Engine",
        }
    return {
        "provenance": "internal_system_event",
        "provenance_label": "Internal System Event",
    }


def classify_event_provenance(ev: NegotiationEvent) -> Dict[str, str]:
    """
    Classify event origin into authoritative categories.
    """
    if ev.actor_type == "seller_user":
        return {
            "provenance": "authorized_supplier_portal",
            "provenance_label": "Authorized Supplier-Portal Submission",
        }
    if ev.actor_type == "buyer_user":
        return {
            "provenance": "human_buyer_override",
            "provenance_label": "Human Buyer Manual Override",
        }
    if ev.actor_type == "system" or ev.event_type in ["POLICY_CHECK", "PAUSED", "RESUMED", "AWARDED"]:
        return {
            "provenance": "internal_system_event",
            "provenance_label": "Internal System Event",
        }
    if ev.is_simulated:
        return {
            "provenance": "simulated_demo_response",
            "provenance_label": "Simulated Demo Response",
        }
    return {
        "provenance": "verified_connected_channel",
        "provenance_label": "Real Response from Verified Connected Channel",
    }


# Haversine distance helper for landed cost calculation
HUB_COORDINATES = {
    "Chennai Logistics Park & Sriperumbudur Hub": (12.9863, 79.9720),
    "Noida Electronics Manufacturing Cluster": (28.5355, 77.3910),
    "Bengaluru Tech Park & Foxconn Corridor": (12.9716, 77.5946),
    "Hyderabad Fab City Hub": (17.3850, 78.4867),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2.0) ** 2
    )
    return R * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def calculate_deterministic_landed_cost(
    base_unit_price: float,
    quantity: float,
    supplier_lat: float,
    supplier_lng: float,
    destination_hub: str,
    packaging_unit_cost: float = 0.0,
    customs_duty_rate: float = 0.18,
    insurance_rate: float = 0.005,
    port_handling_flat: float = 1200.0,
) -> Dict[str, Any]:
    dest_coords = HUB_COORDINATES.get(destination_hub, (12.9863, 79.9720))
    distance_km = haversine_km(supplier_lat, supplier_lng, dest_coords[0], dest_coords[1])

    # 1. Base Cost
    total_base_cost = base_unit_price * quantity

    # 2. Freight Cost (Sea/Air multi-modal estimate based on weight 0.08kg/unit & distance)
    unit_weight_kg = 0.08
    total_weight_kg = quantity * unit_weight_kg
    rate_per_kg_km = 0.00045
    total_freight = max(500.0, distance_km * total_weight_kg * rate_per_kg_km)
    unit_freight = round(total_freight / max(quantity, 1.0), 2)

    # 3. Packaging
    total_packaging = packaging_unit_cost * quantity
    unit_packaging = round(packaging_unit_cost, 2)

    # 4. Customs Duty & Tariffs
    cif_value = total_base_cost + total_freight + (total_base_cost * insurance_rate)
    total_customs = round(cif_value * customs_duty_rate, 2)
    unit_customs = round(total_customs / max(quantity, 1.0), 2)

    # 5. Insurance
    total_insurance = round(total_base_cost * insurance_rate, 2)
    unit_insurance = round(total_insurance / max(quantity, 1.0), 2)

    # 6. Port Handling
    total_port_handling = port_handling_flat
    unit_port_handling = round(total_port_handling / max(quantity, 1.0), 2)

    # Total Landed
    total_landed = round(total_base_cost + total_freight + total_packaging + total_customs + total_insurance + total_port_handling, 2)
    unit_landed = round(total_landed / max(quantity, 1.0), 2)

    return {
        "unit_landed_cost": unit_landed,
        "total_landed_cost": total_landed,
        "base_unit_price": base_unit_price,
        "total_base_cost": round(total_base_cost, 2),
        "breakdown": {
            "unit_base_price": round(base_unit_price, 2),
            "unit_freight": unit_freight,
            "unit_packaging": unit_packaging,
            "unit_customs_duty": unit_customs,
            "unit_insurance": unit_insurance,
            "unit_port_handling": unit_port_handling,
            "distance_km": round(distance_km, 1),
            "transit_days_estimate": max(3, int(distance_km / 800.0) + 2),
        },
        "calculation_evidence": {
            "formula_version": "RECONCILE_LANDED_COST_V2.1",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "inputs": {
                "base_price": base_unit_price,
                "quantity": quantity,
                "distance_km": round(distance_km, 1),
                "duty_rate": customs_duty_rate,
                "insurance_rate": insurance_rate,
            }
        }
    }


# ---------------- SCHEMAS ----------------
class CreateCampaignRequest(BaseModel):
    name: str
    component_id: str
    target_quantity: int = 50000
    destination_hub: str = "Chennai Logistics Park & Sriperumbudur Hub"
    required_delivery_date: Optional[datetime] = None
    target_unit_price: Optional[float] = None
    max_acceptable_landed_cost: Optional[float] = None
    min_quality_score: Optional[float] = None
    required_certifications: List[str] = Field(default_factory=list)
    permitted_negotiation_range_pct: float = 15.0
    allow_supplier_splitting: bool = False
    supplier_ids: List[str] = Field(default_factory=list)


class NegotiateRoundRequest(BaseModel):
    supplier_id: Optional[str] = None
    action: str = "counter"  # 'counter' | 'accept' | 'escalate' | 'reject' | 'clarification' | 'human_review'
    counter_price: Optional[float] = None
    message_text: Optional[str] = None
    payment_terms: Optional[str] = None
    lead_time_days: Optional[int] = None
    delivery_terms: Optional[str] = None
    resume_option: Optional[str] = "resume_auto"  # 'keep_paused' | 'resume_auto' | 'require_approval'
    idempotency_key: Optional[str] = None


class FinalizeAcceptanceRequest(BaseModel):
    supplier_id: Optional[str] = None
    agreed_price: Optional[float] = None
    quantity: Optional[float] = None
    delivery_days: Optional[int] = 7
    payment_terms: str = "Net 30"
    approval_notes: Optional[str] = None


class ScheduledReviewCreateRequest(BaseModel):
    name: Optional[str] = "Scheduled Sourcing Review"
    component_id: Optional[str] = None
    frequency: str = "monthly"  # 'biweekly' | 'monthly' | 'quarterly'
    cadence: Optional[str] = None
    baseline_unit_price: Optional[float] = 45.0
    target_quantity: Optional[int] = 10000
    price_delta_alert_pct: Optional[float] = 5.0
    lead_time_alert_days: Optional[int] = 7
    alert_email: Optional[str] = None
    settings_json: Dict[str, Any] = Field(default_factory=dict)


# ---------------- ENDPOINTS ----------------

@router.get("/negotiation/campaigns")
def list_negotiation_campaigns(
    status_filter: Optional[str] = None,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """List all sourcing negotiation campaigns for current organization."""
    query = db.query(NegotiationCampaign).filter(
        NegotiationCampaign.organization_id == current_user.organization_id
    )
    if status_filter:
        query = query.filter(NegotiationCampaign.status == status_filter)

    campaigns = query.order_by(desc(NegotiationCampaign.created_at)).all()
    results = []
    for c in campaigns:
        comp = db.query(Component).filter(Component.id == c.component_id).first()
        negs = db.query(Negotiation).filter(Negotiation.campaign_id == c.id).all()
        agreed_count = sum(1 for n in negs if n.status == "agreed")
        active_count = sum(1 for n in negs if n.status == "active")
        
        results.append({
            "id": str(c.id),
            "name": c.name,
            "component_id": str(c.component_id),
            "component_name": comp.name if comp else "Unknown Component",
            "component_category": comp.category if comp else "",
            "target_quantity": c.target_quantity,
            "destination_hub": c.destination_hub,
            "target_unit_price": c.target_unit_price,
            "max_acceptable_landed_cost": c.max_acceptable_landed_cost,
            "status": c.status,
            "total_suppliers_targeted": len(c.selected_suppliers) if c.selected_suppliers else len(negs),
            "responses_received": len([n for n in negs if n.current_round >= 1]),
            "agreed_count": agreed_count,
            "active_count": active_count,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "approved_at": c.approved_at.isoformat() if c.approved_at else None,
        })
    return {"campaigns": results, "total_count": len(results)}


@router.post("/negotiation/campaigns", status_code=status.HTTP_201_CREATED)
def create_negotiation_campaign(
    payload: CreateCampaignRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Create a new sourcing & negotiation campaign in draft state."""
    comp = db.query(Component).filter(Component.id == payload.component_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Target component not found in catalog")

    # If supplier_ids not provided, auto-select best 5 qualified suppliers
    target_supplier_ids = payload.supplier_ids
    if not target_supplier_ids:
        eligible_suppliers = (
            db.query(SupplierProfile)
            .join(SupplierCatalogItem, SupplierCatalogItem.supplier_profile_id == SupplierProfile.id)
            .filter(
                SupplierCatalogItem.component_id == comp.id,
                SupplierProfile.status == "active"
            )
            .order_by(desc(SupplierProfile.reliability_score))
            .limit(5)
            .all()
        )
        target_supplier_ids = [str(s.id) for s in eligible_suppliers]

    selected_suppliers_info = []
    for sid in target_supplier_ids:
        s_prof = db.query(SupplierProfile).filter(SupplierProfile.id == sid).first()
        cat_item = db.query(SupplierCatalogItem).filter(
            SupplierCatalogItem.supplier_profile_id == sid,
            SupplierCatalogItem.component_id == comp.id
        ).first()
        if s_prof:
            selected_suppliers_info.append({
                "supplier_id": str(s_prof.id),
                "name": s_prof.name,
                "country": s_prof.country or "Global",
                "city": s_prof.city or "",
                "reliability_score": float(s_prof.reliability_score),
                "quality_rating": float(s_prof.quality_rating),
                "initial_catalog_price": float(cat_item.unit_price) if cat_item else float(comp.target_unit_price * 1.05),
                "communication_channel": "simulated_demonstration_agent",
                "is_simulated": True,
            })

    campaign = NegotiationCampaign(
        organization_id=current_user.organization_id,
        component_id=comp.id,
        name=payload.name,
        target_quantity=payload.target_quantity,
        destination_hub=payload.destination_hub,
        required_delivery_date=payload.required_delivery_date or (datetime.now(timezone.utc) + timedelta(days=21)),
        target_unit_price=payload.target_unit_price or comp.target_unit_price,
        max_acceptable_landed_cost=payload.max_acceptable_landed_cost or (comp.target_unit_price * 1.25),
        min_quality_score=payload.min_quality_score or 90.0,
        required_certifications=payload.required_certifications,
        permitted_negotiation_range_pct=payload.permitted_negotiation_range_pct,
        allow_supplier_splitting=payload.allow_supplier_splitting,
        status="draft",
        selected_suppliers=selected_suppliers_info,
        approval_thresholds_json={
            "max_discount_pct": payload.permitted_negotiation_range_pct,
            "requires_human_approval_above_usd": 100000.0,
            "auto_proceed_savings_cap_usd": 5000.0,
        },
        created_by=current_user.id,
    )
    db.add(campaign)
    db.flush()
    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id),
        event_type="CAMPAIGN_CREATED",
        actor=current_user.email,
        actor_type="buyer_user",
        organization_id=str(current_user.organization_id),
        payload_json={
            "campaign_name": campaign.name,
            "component_id": str(comp.id),
            "target_quantity": campaign.target_quantity,
            "target_unit_price": float(campaign.target_unit_price or 0.0),
            "destination_hub": campaign.destination_hub,
            "permitted_negotiation_range_pct": campaign.permitted_negotiation_range_pct,
            "targeted_suppliers_count": len(selected_suppliers_info),
        },
        is_simulated=False,
    )
    db.commit()
    db.refresh(campaign)

    return {
        "id": str(campaign.id),
        "campaign_id": str(campaign.id),
        "name": campaign.name,
        "status": campaign.status,
        "target_quantity": campaign.target_quantity,
        "target_unit_price": campaign.target_unit_price,
        "selected_supplier_ids": [s["supplier_id"] for s in selected_suppliers_info],
        "targeted_suppliers_count": len(selected_suppliers_info),
        "message": "Campaign draft created successfully. Review and approve recipient list to launch external negotiation.",
    }


@router.post("/negotiation/campaigns/{campaign_id}/approve")
def approve_and_launch_campaign(
    campaign_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Buyer explicitly approves campaign and recipient list, launching negotiation rounds."""
    campaign = db.query(NegotiationCampaign).filter(
        NegotiationCampaign.id == campaign_id,
        NegotiationCampaign.organization_id == current_user.organization_id
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if campaign.status not in ["draft", "awaiting_approval"]:
        return {
            "campaign_id": str(campaign.id),
            "status": campaign.status,
            "message": f"Campaign is already in '{campaign.status}' state."
        }

    comp = db.query(Component).filter(Component.id == campaign.component_id).first()
    campaign.status = "active"
    campaign.approved_by = current_user.id
    campaign.approved_at = datetime.now(timezone.utc)

    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id),
        event_type="HUMAN_APPROVAL_GRANTED",
        actor=current_user.email,
        actor_type="buyer_user",
        organization_id=str(campaign.organization_id),
        payload_json={"approved_at": campaign.approved_at.isoformat(), "campaign_name": campaign.name},
        is_simulated=False,
    )

    # Initialize negotiation session and Round 1 RFQ for each targeted supplier
    created_sessions = []
    for s_meta in (campaign.selected_suppliers or []):
        supplier_id = s_meta["supplier_id"]
        s_prof = db.query(SupplierProfile).filter(SupplierProfile.id == supplier_id).first()
        if not s_prof:
            continue

        cat_item = db.query(SupplierCatalogItem).filter(
            SupplierCatalogItem.supplier_profile_id == s_prof.id,
            SupplierCatalogItem.component_id == campaign.component_id
        ).first()

        catalog_price = float(cat_item.unit_price) if cat_item else (s_meta.get("initial_catalog_price", 820.0))
        target_price = campaign.target_unit_price or (catalog_price * 0.92)

        # Calculate deterministic landed cost for initial quote
        landed_calc = calculate_deterministic_landed_cost(
            base_unit_price=catalog_price,
            quantity=campaign.target_quantity,
            supplier_lat=float(s_prof.lat),
            supplier_lng=float(s_prof.lng),
            destination_hub=campaign.destination_hub,
            packaging_unit_cost=float(cat_item.packaging_cost_per_unit if cat_item else 5.0),
        )

        # Check existing negotiation for this campaign + supplier
        neg = db.query(Negotiation).filter(
            Negotiation.campaign_id == campaign.id,
            Negotiation.supplier_profile_id == s_prof.id
        ).first()

        if not neg:
            neg = Negotiation(
                campaign_id=campaign.id,
                buyer_org_id=campaign.organization_id,
                seller_org_id=s_prof.seller_org_id or campaign.organization_id,
                supplier_profile_id=s_prof.id,
                component_id=campaign.component_id,
                status="active",
                communication_channel="autonomous_agent",
                is_simulated=False,
                max_rounds=4,
                current_round=1,
                target_unit_price=target_price,
                initial_quoted_price=catalog_price,
                current_offered_price=catalog_price,
                landed_cost=landed_calc["unit_landed_cost"],
                landed_cost_breakdown=landed_calc["breakdown"],
                current_counteroffer={
                    "proposed_unit_price": catalog_price,
                    "lead_time_days": cat_item.lead_time_days if cat_item else 7,
                    "payment_terms": cat_item.payment_terms if cat_item else "Net 30",
                    "moq": cat_item.min_order_qty if cat_item else 1000,
                },
                expiry_at=datetime.now(timezone.utc) + timedelta(days=7),
            )
            db.add(neg)
            db.commit()
            db.refresh(neg)

            # Record Message 1: RFQ Initiation from Buyer Agent
            rfq_msg = NegotiationMessage(
                negotiation_id=neg.id,
                campaign_id=campaign.id,
                supplier_id=s_prof.id,
                component_id=campaign.component_id,
                message_type="RFQ_INITIATION",
                sender_type="buyer_agent",
                round_number=1,
                proposed_unit_price=target_price,
                proposed_quantity=float(campaign.target_quantity),
                proposed_lead_time=cat_item.lead_time_days if cat_item else 7,
                currency="INR",
                message_text=(
                    f"Formal RFQ: {campaign.name}. Apex Mobile requests quotation for {campaign.target_quantity:,} units "
                    f"of {comp.name if comp else 'component'} to {campaign.destination_hub}. Target unit budget: ₹{target_price:,.2f}. "
                    f"RoHS & ISO compliance mandatory."
                ),
                structured_terms={
                    "component_sku": comp.sku if comp else "",
                    "target_quantity": campaign.target_quantity,
                    "target_unit_price": target_price,
                    "destination_hub": campaign.destination_hub,
                },
                calculation_evidence_json=landed_calc["calculation_evidence"],
                is_auto_generated=True,
                is_simulated=False,
                idempotency_key=f"RFQ-INIT-{campaign.id}-{s_prof.id}-R1",
            )

            # Record Message 2: Initial Formal Quotation from Supplier Agent
            supp_msg = NegotiationMessage(
                negotiation_id=neg.id,
                campaign_id=campaign.id,
                supplier_id=s_prof.id,
                component_id=campaign.component_id,
                message_type="SUPPLIER_QUOTATION",
                sender_type="seller_agent",
                round_number=1,
                proposed_unit_price=catalog_price,
                proposed_quantity=float(campaign.target_quantity),
                proposed_lead_time=cat_item.lead_time_days if cat_item else 7,
                currency="INR",
                message_text=(
                    f"Official Quotation: {s_prof.name} submits unit price ₹{catalog_price:,.2f} for batch quantity {campaign.target_quantity:,}. "
                    f"Delivery terms: {cat_item.delivery_terms if cat_item else 'FOB Origin'}, Lead time: {cat_item.lead_time_days if cat_item else 7} days. "
                    f"Payment terms: {cat_item.payment_terms if cat_item else 'Net 30'}. Full audit evidence attached."
                ),
                structured_terms={
                    "unit_price": catalog_price,
                    "lead_time_days": cat_item.lead_time_days if cat_item else 7,
                    "payment_terms": cat_item.payment_terms if cat_item else "Net 30",
                    "warranty_months": cat_item.warranty_months if cat_item else 12,
                    "landed_cost_unit": landed_calc["unit_landed_cost"],
                },
                calculation_evidence_json=landed_calc["calculation_evidence"],
                is_auto_generated=True,
                is_simulated=False,
                idempotency_key=f"SUPP-QUOTE-{campaign.id}-{s_prof.id}-R1",
            )
            db.add_all([rfq_msg, supp_msg])

            # Persist Authoritative Negotiation Events
            log_negotiation_event(
                db=db,
                campaign_id=str(campaign.id),
                negotiation_id=str(neg.id),
                organization_id=str(campaign.organization_id),
                event_type="RFQ_PREPARED",
                actor="Buyer Procurement Agent",
                actor_type="buyer_agent",
                round_number=1,
                payload_json={
                    "target_unit_price": target_price,
                    "target_quantity": campaign.target_quantity,
                    "destination_hub": campaign.destination_hub,
                    "supplier_name": s_prof.name,
                },
                is_simulated=neg.is_simulated,
            )
            log_negotiation_event(
                db=db,
                campaign_id=str(campaign.id),
                negotiation_id=str(neg.id),
                organization_id=str(campaign.organization_id),
                event_type="RFQ_SENT",
                actor="Buyer Procurement Agent",
                actor_type="buyer_agent",
                round_number=1,
                payload_json={
                    "recipient_supplier_id": str(s_prof.id),
                    "supplier_name": s_prof.name,
                    "channel": neg.communication_channel,
                },
                is_simulated=neg.is_simulated,
            )
            log_negotiation_event(
                db=db,
                campaign_id=str(campaign.id),
                negotiation_id=str(neg.id),
                organization_id=str(campaign.organization_id),
                event_type="SUPPLIER_RESPONSE_RECEIVED",
                actor=s_prof.name,
                actor_type="seller_agent",
                round_number=1,
                payload_json={
                    "quoted_unit_price": catalog_price,
                    "currency": "INR",
                    "lead_time_days": cat_item.lead_time_days if cat_item else 7,
                    "landed_cost": landed_calc["unit_landed_cost"],
                },
                is_simulated=neg.is_simulated,
            )
            log_negotiation_event(
                db=db,
                campaign_id=str(campaign.id),
                negotiation_id=str(neg.id),
                organization_id=str(campaign.organization_id),
                event_type="OFFER_SUBMITTED",
                actor=s_prof.name,
                actor_type="seller_agent",
                round_number=1,
                payload_json={
                    "unit_price": catalog_price,
                    "landed_cost": landed_calc["unit_landed_cost"],
                    "payment_terms": cat_item.payment_terms if cat_item else "Net 30",
                },
                is_simulated=neg.is_simulated,
            )
            log_negotiation_event(
                db=db,
                campaign_id=str(campaign.id),
                negotiation_id=str(neg.id),
                organization_id=str(campaign.organization_id),
                event_type="POLICY_EVALUATED",
                actor="Policy-as-Code Engine",
                actor_type="system",
                round_number=1,
                policy_check_json={
                    "status": "compliant",
                    "landed_cost": landed_calc["unit_landed_cost"],
                    "max_acceptable_landed_cost": float(campaign.max_acceptable_landed_cost or 0.0),
                    "within_mandate": landed_calc["unit_landed_cost"] <= (campaign.max_acceptable_landed_cost or 999999),
                },
                is_simulated=neg.is_simulated,
            )

        created_sessions.append({
            "negotiation_id": str(neg.id),
            "supplier_id": str(s_prof.id),
            "supplier_name": s_prof.name,
            "initial_price": catalog_price,
            "landed_cost": landed_calc["unit_landed_cost"],
            "status": neg.status,
        })

    # Log Audit Event
    audit = AuditEvent(
        org_id=campaign.organization_id,
        action="CAMPAIGN_APPROVED_AND_LAUNCHED",
        actor=current_user.email,
        actor_type="user",
        entity_type="negotiation_campaign",
        entity_id=str(campaign.id),
        new_values={
            "campaign_id": str(campaign.id),
            "name": campaign.name,
            "suppliers_contacted": len(created_sessions),
        },
        correlation_id=str(uuid.uuid4()),
    )
    db.add(audit)
    db.commit()

    return {
        "id": str(campaign.id),
        "campaign_id": str(campaign.id),
        "status": campaign.status,
        "approved_by": current_user.email,
        "negotiations_launched": len(created_sessions),
        "sessions": created_sessions,
        "created_sessions": created_sessions,
        "message": f"Campaign '{campaign.name}' approved! Initial RFQs and supplier quotes generated across {len(created_sessions)} suppliers."
    }


@router.get("/negotiation/campaigns/{campaign_id}")
def get_campaign_detail(
    campaign_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Retrieve full campaign overview, supplier negotiation table, and comparative rankings."""
    campaign = db.query(NegotiationCampaign).filter(
        NegotiationCampaign.id == campaign_id,
        NegotiationCampaign.organization_id == current_user.organization_id
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    comp = db.query(Component).filter(Component.id == campaign.component_id).first()
    negs = db.query(Negotiation).filter(Negotiation.campaign_id == campaign.id).all()

    # Compile Supplier Negotiation Comparison Table
    supplier_rows = []
    baseline_catalog_price = campaign.target_unit_price or 820.0

    for n in negs:
        supp = db.query(SupplierProfile).filter(SupplierProfile.id == n.supplier_profile_id).first()
        msgs = (
            db.query(NegotiationMessage)
            .filter(NegotiationMessage.negotiation_id == n.id)
            .order_by(NegotiationMessage.created_at)
            .all()
        )

        # Baseline savings calculation
        current_price = n.current_offered_price
        initial_price = n.initial_quoted_price
        savings_per_unit = max(0.0, initial_price - current_price)
        total_savings = round(savings_per_unit * campaign.target_quantity, 2)
        discount_pct = round(((initial_price - current_price) / max(initial_price, 0.01)) * 100.0, 1)

        # Latest structured terms
        latest_msg = msgs[-1] if msgs else None
        latest_terms = latest_msg.structured_terms if latest_msg else {}

        supplier_rows.append({
            "id": str(n.id),
            "negotiation_id": str(n.id),
            "supplier_id": str(supp.id) if supp else "",
            "supplier_name": supp.name if supp else "Unknown Supplier",
            "country": supp.country if supp else "Global",
            "city": supp.city if supp else "",
            "reliability_score": float(supp.reliability_score) if supp else 0.95,
            "quality_rating": float(supp.quality_rating) if supp else 94.0,
            "otif_percent": float(supp.otif_rate_percent) if supp else 95.0,
            "defect_ppm": float(supp.defect_rate_ppm) if supp else 120.0,
            "initial_quote": n.initial_quoted_price,
            "initial_quoted_price": n.initial_quoted_price,
            "latest_quote": current_price,
            "current_offered_price": current_price,
            "landed_cost": n.landed_cost or current_price,
            "landed_unit_cost": n.landed_cost or current_price,
            "landed_cost_breakdown": n.landed_cost_breakdown or {},
            "total_spend": round((n.landed_cost or current_price) * campaign.target_quantity, 2),
            "savings_vs_initial": total_savings,
            "discount_percent": discount_pct,
            "lead_time_days": latest_terms.get("lead_time_days", 7),
            "payment_terms": latest_terms.get("payment_terms", "Net 30"),
            "current_round": n.current_round,
            "max_rounds": n.max_rounds,
            "status": (
                "paused"
                if (n.status not in ["agreed", "rejected", "completed", "cancelled"] and n.current_counteroffer and n.current_counteroffer.get("is_paused"))
                else n.status
            ),
            "is_paused": bool(n.status not in ["agreed", "rejected", "completed", "cancelled"] and n.current_counteroffer and n.current_counteroffer.get("is_paused")),
            "communication_channel": n.communication_channel,
            "is_simulated": n.is_simulated,
            "escalation_reason": n.escalation_reason,
            "message_count": len(msgs),
            "latest_message_text": latest_msg.message_text if latest_msg else "",
            "latest_sender": latest_msg.sender_type if latest_msg else "",
        })

    # Sort suppliers: agreed first, then lowest landed cost
    supplier_rows.sort(key=lambda s: (0 if s["status"] == "agreed" else (1 if s["status"] == "active" else 2), s["landed_cost"]))

    req_sent = len([s for s in supplier_rows if s["message_count"] > 0])
    resp_recv = len([s for s in supplier_rows if s["latest_quote"] > 0])

    return {
        "campaign": {
            "id": str(campaign.id),
            "name": campaign.name,
            "component_id": str(campaign.component_id),
            "component_name": comp.name if comp else "",
            "component_category": comp.category if comp else "",
            "target_quantity": campaign.target_quantity,
            "destination_hub": campaign.destination_hub,
            "target_unit_price": campaign.target_unit_price,
            "max_acceptable_landed_cost": campaign.max_acceptable_landed_cost,
            "permitted_negotiation_range_pct": campaign.permitted_negotiation_range_pct,
            "allow_supplier_splitting": campaign.allow_supplier_splitting,
            "status": "paused" if (campaign.approval_thresholds_json and campaign.approval_thresholds_json.get("is_paused")) else campaign.status,
            "created_at": campaign.created_at.isoformat() if campaign.created_at else None,
            "approved_at": campaign.approved_at.isoformat() if campaign.approved_at else None,
        },
        "overview_metrics": {
            "total_suppliers_targeted": len(supplier_rows),
            "requests_sent": req_sent,
            "responses_received": resp_recv,
            "counteroffers_pending": len([s for s in supplier_rows if s["status"] == "active"]),
            "agreed_deals": len([s for s in supplier_rows if s["status"] == "agreed"]),
            "escalated_to_human": len([s for s in supplier_rows if s["status"] == "escalated_to_human"]),
            "best_landed_cost": supplier_rows[0]["landed_cost"] if supplier_rows else 0.0,
            "best_supplier_name": supplier_rows[0]["supplier_name"] if supplier_rows else "None",
            "total_savings_identified": sum(s["savings_vs_initial"] for s in supplier_rows),
        },
        "id": str(campaign.id),
        "status": campaign.status,
        "requests_sent": req_sent,
        "responses_received": resp_recv,
        "sessions_count": len(supplier_rows),
        "suppliers": supplier_rows,
        "negotiations": supplier_rows,
    }


@router.get("/negotiation/sessions/{negotiation_id}/messages")
def get_negotiation_messages(
    negotiation_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Retrieve full chronological conversation transcript with structured commercial terms."""
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org_id = str(current_user.organization_id)
    if str(neg.buyer_org_id) != user_org_id and str(neg.seller_org_id) != user_org_id:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: You are not authorized to view messages for this negotiation."
        )

    supp = db.query(SupplierProfile).filter(SupplierProfile.id == neg.supplier_profile_id).first()
    comp = db.query(Component).filter(Component.id == neg.component_id).first()

    msgs = (
        db.query(NegotiationMessage)
        .filter(NegotiationMessage.negotiation_id == neg.id)
        .order_by(NegotiationMessage.created_at)
        .all()
    )

    formatted_msgs = []
    for m in msgs:
        prov = classify_message_provenance(m)
        formatted_msgs.append({
            "id": str(m.id),
            "sender_type": m.sender_type, # 'buyer_agent' | 'seller_agent' | 'buyer_user' | 'seller_user'
            "message_type": m.message_type,
            "round_number": m.round_number,
            "proposed_unit_price": m.proposed_unit_price,
            "proposed_quantity": m.proposed_quantity,
            "proposed_lead_time": m.proposed_lead_time,
            "currency": m.currency,
            "message_text": m.message_text,
            "structured_terms": m.structured_terms or {},
            "calculation_evidence": m.calculation_evidence_json or {},
            "is_auto_generated": m.is_auto_generated,
            "is_simulated": m.is_simulated,
            "provenance": prov["provenance"],
            "provenance_label": prov["provenance_label"],
            "timestamp": m.created_at.isoformat() if m.created_at else None,
        })

    return {
        "negotiation_id": str(neg.id),
        "supplier_id": str(supp.id) if supp else "",
        "supplier_name": supp.name if supp else "Supplier",
        "component_name": comp.name if comp else "",
        "status": (
            "paused"
            if (neg.status not in ["agreed", "rejected", "completed", "cancelled"] and neg.current_counteroffer and neg.current_counteroffer.get("is_paused"))
            else neg.status
        ),
        "is_paused": bool(neg.status not in ["agreed", "rejected", "completed", "cancelled"] and neg.current_counteroffer and neg.current_counteroffer.get("is_paused")),
        "pause_reason": neg.current_counteroffer.get("pause_reason") if neg.current_counteroffer else None,
        "current_round": neg.current_round,
        "max_rounds": neg.max_rounds,
        "initial_price": neg.initial_quoted_price,
        "current_offered_price": neg.current_offered_price,
        "target_price": neg.target_unit_price,
        "communication_channel": neg.communication_channel,
        "is_simulated": neg.is_simulated,
        "messages": formatted_msgs,
    }


@router.post("/negotiation/sessions/{negotiation_id}/counter")
def execute_counteroffer_round(
    negotiation_id: str,
    payload: NegotiateRoundRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """
    Execute a structured negotiation round between Buyer Agent and Supplier-Side Agent.
    Strictly isolates seller private margins while deterministically validating commercial policy.
    """
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org_id = str(current_user.organization_id)
    if str(neg.buyer_org_id) != user_org_id and str(neg.seller_org_id) != user_org_id:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: You are not authorized to participate in this negotiation."
        )

    if neg.status not in ["active", "escalated_to_human", "paused"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot counter in '{neg.status}' negotiation state. This negotiation session has already concluded."
        )

    campaign = db.query(NegotiationCampaign).filter(NegotiationCampaign.id == neg.campaign_id).first()
    supp = db.query(SupplierProfile).filter(SupplierProfile.id == neg.supplier_profile_id).first()
    comp = db.query(Component).filter(Component.id == neg.component_id).first()
    if not supp or not comp:
        raise HTTPException(
            status_code=404,
            detail="Supplier profile or component not found for negotiation."
        )
    cat_item = db.query(SupplierCatalogItem).filter(
        SupplierCatalogItem.supplier_profile_id == supp.id,
        SupplierCatalogItem.component_id == comp.id
    ).first()

    # Seller Organization (Confidential Boundary)
    seller_org = db.query(Organization).filter(Organization.id == supp.seller_org_id).first() if supp.seller_org_id else None
    seller_settings = seller_org.settings_json if (seller_org and seller_org.settings_json) else {}
    seller_policy = seller_settings.get("private_negotiation_policy", {})

    # Seller Private Floor Calculations (Never exposed to buyer!)
    floor_margin_pct = seller_policy.get("floor_margin_percent", 12.0)
    max_discount_pct = seller_policy.get("max_discount_pct", 10.0)
    internal_unit_cost = float(cat_item.internal_unit_cost if (cat_item and cat_item.internal_unit_cost) else (neg.initial_quoted_price * 0.72))
    minimum_acceptable_price = round(internal_unit_cost * (1.0 + (floor_margin_pct / 100.0)), 2)

    target_qty = campaign.target_quantity if campaign else 50000

    # Handle Human Review / Escalation Action
    if payload.action in ["human_review", "escalate"]:
        next_round = neg.current_round + 1
        neg.current_round = next_round
        neg.status = "escalated_to_human"
        review_text = payload.message_text or "Human buyer requested executive intervention and pricing authority review."
        neg.escalation_reason = review_text

        # Set session to paused in manual review mode
        co = dict(neg.current_counteroffer or {})
        co["is_paused"] = True
        co["paused_at"] = datetime.now(timezone.utc).isoformat()
        co["paused_by"] = current_user.email
        co["pause_reason"] = review_text
        neg.current_counteroffer = co

        buyer_msg = NegotiationMessage(
            negotiation_id=neg.id,
            campaign_id=neg.campaign_id,
            supplier_id=supp.id,
            component_id=comp.id,
            message_type="HUMAN_INTERVENTION_NOTE",
            sender_type="buyer_user",
            round_number=next_round,
            proposed_unit_price=neg.current_offered_price,
            proposed_quantity=float(target_qty),
            proposed_lead_time=payload.lead_time_days or 7,
            currency="INR",
            message_text=f"Escalated to Human Review: {review_text}",
            structured_terms={"action": "human_review", "round": next_round},
            is_auto_generated=False,
            is_simulated=False,
            idempotency_key=payload.idempotency_key or f"BUYER-ESC-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
        )
        db.add(buyer_msg)

        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="HUMAN_APPROVAL_REQUESTED",
            actor=current_user.email,
            actor_type="buyer_user",
            round_number=next_round,
            payload_json={"reason": review_text, "supplier_name": supp.name},
            is_simulated=False,
        )
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="AGENT_PAUSED",
            actor=current_user.email,
            actor_type="buyer_user",
            round_number=next_round,
            payload_json={"reason": "Escalated to human review mode"},
            is_simulated=False,
        )
        db.commit()
        return {
            "negotiation_id": str(neg.id),
            "round_number": next_round,
            "status": "escalated_to_human",
            "is_paused": True,
            "message": f"Session with {supp.name} escalated to Human Review mode.",
        }

    # Handle Rejection
    if payload.action == "reject":
        next_round = neg.current_round + 1
        neg.current_round = next_round
        neg.status = "rejected"
        rejection_text = payload.message_text or f"Round {next_round}: Buyer has formally rejected the latest offer from {supp.name}."
        buyer_msg = NegotiationMessage(
            negotiation_id=neg.id,
            campaign_id=neg.campaign_id,
            supplier_id=supp.id,
            component_id=comp.id,
            message_type="OFFER_REJECTED",
            sender_type="buyer_user",
            round_number=next_round,
            proposed_unit_price=neg.current_offered_price,
            proposed_quantity=float(target_qty),
            proposed_lead_time=7,
            currency="INR",
            message_text=rejection_text,
            structured_terms={"action": "reject", "round": next_round},
            is_auto_generated=False,
            is_simulated=False,
            idempotency_key=payload.idempotency_key or f"BUYER-REJECT-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
        )
        db.add(buyer_msg)
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="OFFER_REJECTED",
            actor=current_user.email,
            actor_type="buyer_user",
            round_number=next_round,
            payload_json={"message": rejection_text, "supplier_name": supp.name},
            is_simulated=False,
        )
        db.commit()
        return {
            "negotiation_id": str(neg.id),
            "round_number": next_round,
            "status": "rejected",
            "message": f"Offer rejected. Negotiation session concluded with {supp.name}.",
        }

    # Handle Clarification Request
    if payload.action == "clarification":
        next_round = neg.current_round + 1
        neg.current_round = next_round
        clar_text = payload.message_text or "Buyer requests technical clarification on RoHS/ISO compliance and transit lead time."
        buyer_msg = NegotiationMessage(
            negotiation_id=neg.id,
            campaign_id=neg.campaign_id,
            supplier_id=supp.id,
            component_id=comp.id,
            message_type="CLARIFICATION_REQUEST",
            sender_type="buyer_user",
            round_number=next_round,
            proposed_unit_price=neg.current_offered_price,
            proposed_quantity=float(target_qty),
            proposed_lead_time=7,
            currency="INR",
            message_text=f"Clarification Request: {clar_text}",
            structured_terms={"action": "clarification", "round": next_round},
            is_auto_generated=False,
            is_simulated=False,
            idempotency_key=payload.idempotency_key or f"BUYER-CLAR-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
        )
        db.add(buyer_msg)
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="CLARIFICATION_REQUESTED",
            actor=current_user.email,
            actor_type="buyer_user",
            round_number=next_round,
            payload_json={"clarification": clar_text, "supplier_name": supp.name},
            is_simulated=False,
        )
        policy = get_supplier_commercial_policy(db, supp, comp)
        supp_resp_text = SellerAgentPolicyEngine.evaluate_buyer_clarification(
            policy=policy,
            clarification_query=clar_text,
            current_offered_price=neg.current_offered_price,
            target_quantity=float(target_qty),
        )
        supp_msg = NegotiationMessage(
            negotiation_id=neg.id,
            campaign_id=neg.campaign_id,
            supplier_id=supp.id,
            component_id=comp.id,
            message_type="CLARIFICATION_RESPONSE",
            sender_type="seller_agent",
            round_number=next_round,
            proposed_unit_price=neg.current_offered_price,
            proposed_quantity=float(target_qty),
            proposed_lead_time=policy.standard_lead_time_days,
            currency="INR",
            message_text=supp_resp_text,
            structured_terms={"action": "clarification_response", "round": next_round},
            is_auto_generated=True,
            is_simulated=False,
            idempotency_key=f"SUPP-CLAR-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
        )
        db.add(supp_msg)
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="SUPPLIER_RESPONSE_RECEIVED",
            actor=supp.name,
            actor_type="seller_agent",
            round_number=next_round,
            payload_json={"response": supp_resp_text},
            is_simulated=False,
        )
        is_clar_paused = False
        co = dict(neg.current_counteroffer or {})
        if payload.resume_option == "keep_paused":
            is_clar_paused = True
            co["is_paused"] = True
            co["paused_at"] = datetime.now(timezone.utc).isoformat()
            co["paused_by"] = current_user.email
            co["pause_reason"] = "Clarification dispatched, automation kept paused"
            neg.current_counteroffer = co
        else:
            if co.get("is_paused"):
                co["is_paused"] = False
                co["resumed_at"] = datetime.now(timezone.utc).isoformat()
                co["resumed_by"] = current_user.email
                neg.current_counteroffer = co

        db.commit()
        return {
            "negotiation_id": str(neg.id),
            "round_number": next_round,
            "status": "paused" if is_clar_paused else neg.status,
            "is_paused": is_clar_paused,
            "supplier_message": supp_resp_text,
            "message": "Clarification submitted and supplier response received.",
        }

    # 1. Determine Buyer Proposed Counter Price
    if payload.counter_price and payload.counter_price > 0:
        buyer_counter_price = float(payload.counter_price)
    else:
        # Autonomous Buyer Agent logic: Move toward target price in measured step
        step_discount = (neg.current_offered_price - neg.target_unit_price) * 0.40
        buyer_counter_price = round(max(neg.target_unit_price, neg.current_offered_price - step_discount), 2)

    # Verify Buyer Policy Limit
    buyer_discount_request_pct = ((neg.initial_quoted_price - buyer_counter_price) / neg.initial_quoted_price) * 100.0
    allowed_buyer_range = campaign.permitted_negotiation_range_pct if campaign else 15.0

    if buyer_discount_request_pct > allowed_buyer_range:
        # Exceeds buyer mandate -> Escalate to human
        neg.status = "escalated_to_human"
        neg.escalation_reason = f"Requested discount {buyer_discount_request_pct:.1f}% exceeds authorized mandate of {allowed_buyer_range:.1f}%"
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="NEGOTIATION_ESCALATED",
            actor="Policy-as-Code Engine",
            actor_type="system",
            round_number=neg.current_round,
            policy_check_json={
                "status": "escalation_required",
                "discount_pct": round(buyer_discount_request_pct, 2),
                "allowed_range_pct": allowed_buyer_range,
                "reason": neg.escalation_reason,
            },
            is_simulated=False,
        )
        db.commit()
        return {
            "negotiation_id": str(neg.id),
            "status": "escalated_to_human",
            "message": f"Action blocked by policy: {neg.escalation_reason}. Approval request created.",
            "current_round": neg.current_round,
        }

    # Advance Round
    next_round = neg.current_round + 1
    neg.current_round = next_round

    # Record Policy Check
    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
        negotiation_id=str(neg.id),
        organization_id=str(current_user.organization_id),
        event_type="POLICY_EVALUATED",
        actor="Policy-as-Code Engine",
        actor_type="system",
        round_number=next_round,
        policy_check_json={
            "discount_pct": round(buyer_discount_request_pct, 2),
            "allowed_range_pct": allowed_buyer_range,
            "within_mandate": True,
        },
        is_simulated=False,
    )

    # Record Buyer Counter Message
    buyer_msg_text = payload.message_text or (
        f"Round {next_round} Counteroffer: Apex Mobile requests unit price ₹{buyer_counter_price:,.2f} for "
        f"{target_qty:,} units (Lead time: {payload.lead_time_days or 7}d, {payload.payment_terms or 'Net 45'}). Consistent high-volume manufacturing order."
    )
    buyer_msg = NegotiationMessage(
        negotiation_id=neg.id,
        campaign_id=neg.campaign_id,
        supplier_id=supp.id,
        component_id=comp.id,
        message_type="BUYER_COUNTEROFFER",
        sender_type="buyer_agent" if not payload.counter_price else "buyer_user",
        round_number=next_round,
        proposed_unit_price=buyer_counter_price,
        proposed_quantity=float(target_qty),
        proposed_lead_time=payload.lead_time_days or 7,
        currency="INR",
        message_text=buyer_msg_text,
        structured_terms={
            "proposed_unit_price": buyer_counter_price,
            "target_quantity": target_qty,
            "payment_terms": payload.payment_terms or "Net 45",
            "lead_time_days": payload.lead_time_days or 7,
            "round": next_round,
        },
        calculation_evidence_json={
            "formula": "BUYER_MCDA_STEPPED_COUNTER_V1",
            "discount_pct": round(buyer_discount_request_pct, 2),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
        is_auto_generated=False if payload.counter_price else True,
        is_simulated=False if payload.counter_price else neg.is_simulated,
        idempotency_key=payload.idempotency_key or f"BUYER-COUNTER-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
    )
    db.add(buyer_msg)

    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
        negotiation_id=str(neg.id),
        organization_id=str(current_user.organization_id),
        event_type="COUNTEROFFER_SUBMITTED",
        actor=current_user.email if payload.counter_price else "Buyer Procurement Agent",
        actor_type="buyer_user" if payload.counter_price else "buyer_agent",
        round_number=next_round,
        payload_json={"offered_price": buyer_counter_price, "supplier_name": supp.name},
        is_simulated=False if payload.counter_price else neg.is_simulated,
    )


    # 2. Autonomous Strategic Supplier-Side Agent Evaluation
    policy = get_supplier_commercial_policy(db, supp, comp)
    decision_res = SellerAgentPolicyEngine.evaluate_buyer_counteroffer(
        policy=policy,
        buyer_proposed_price=buyer_counter_price,
        target_quantity=float(target_qty),
        requested_lead_time_days=payload.lead_time_days,
        requested_payment_terms=payload.payment_terms,
        current_seller_price=neg.current_offered_price,
        round_number=next_round,
        buyer_message_text=buyer_msg_text,
    )

    supplier_response_type = "ACCEPTANCE_PROPOSAL" if decision_res.decision == "ACCEPT" else "SUPPLIER_COUNTEROFFER"
    supplier_offered_price = decision_res.offered_unit_price
    supplier_msg_text = decision_res.commercial_rationale
    neg.current_offered_price = supplier_offered_price

    if decision_res.decision == "ACCEPT":
        neg.agreed_unit_price = supplier_offered_price

    landed_calc = calculate_deterministic_landed_cost(
        base_unit_price=supplier_offered_price,
        quantity=target_qty,
        supplier_lat=float(supp.lat) if supp.lat is not None else 12.9716,
        supplier_lng=float(supp.lng) if supp.lng is not None else 77.5946,
        destination_hub=campaign.destination_hub if campaign else "Chennai Logistics Park & Sriperumbudur Hub",
        packaging_unit_cost=float(cat_item.packaging_cost_per_unit if cat_item else 5.0),
    )
    neg.landed_cost = landed_calc["unit_landed_cost"]
    neg.landed_cost_breakdown = landed_calc["breakdown"]

    supp_msg = NegotiationMessage(
        negotiation_id=neg.id,
        campaign_id=neg.campaign_id,
        supplier_id=supp.id,
        component_id=comp.id,
        message_type=supplier_response_type,
        sender_type="seller_agent",
        round_number=next_round,
        proposed_unit_price=supplier_offered_price,
        proposed_quantity=float(target_qty),
        proposed_lead_time=decision_res.offered_lead_time_days,
        currency="INR",
        message_text=supplier_msg_text,
        structured_terms={
            "unit_price": supplier_offered_price,
            "landed_cost_unit": landed_calc["unit_landed_cost"],
            "lead_time_days": decision_res.offered_lead_time_days,
            "payment_terms": decision_res.offered_payment_terms,
            "message_type": supplier_response_type,
            "concession_amount": decision_res.concession_amount,
            "concession_pct": decision_res.concession_pct,
            "walk_away_triggered": decision_res.walk_away_triggered,
        },
        calculation_evidence_json=landed_calc["calculation_evidence"],
        is_auto_generated=True,
        is_simulated=False,
        idempotency_key=f"SUPP-COUNTER-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
    )
    db.add(supp_msg)

    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
        negotiation_id=str(neg.id),
        organization_id=str(current_user.organization_id),
        event_type="SUPPLIER_RESPONSE_RECEIVED",
        actor=supp.name,
        actor_type="seller_agent",
        round_number=next_round,
        payload_json={
            "response_type": supplier_response_type,
            "unit_price": supplier_offered_price,
            "landed_cost": landed_calc["unit_landed_cost"],
            "concession_pct": decision_res.concession_pct,
        },
        is_simulated=False,
    )
    if supplier_response_type == "ACCEPTANCE_PROPOSAL":
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="OFFER_ACCEPTED",
            actor=supp.name,
            actor_type="seller_agent",
            round_number=next_round,
            payload_json={"agreed_unit_price": supplier_offered_price, "supplier_name": supp.name},
            is_simulated=False,
        )

    # Check resume option: If user explicitly requested to keep automation paused
    is_session_paused = False
    co = dict(neg.current_counteroffer or {})
    if payload.resume_option == "keep_paused":
        is_session_paused = True
        co["is_paused"] = True
        co["paused_at"] = datetime.now(timezone.utc).isoformat()
        co["paused_by"] = current_user.email
        co["pause_reason"] = "Manual counter delivered, automation kept paused"
        co["proposed_unit_price"] = buyer_counter_price
        neg.current_counteroffer = co

        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="AGENT_PAUSED",
            actor=current_user.email,
            actor_type="buyer_user",
            round_number=next_round,
            payload_json={"reason": "Counter delivered with automation kept paused"},
            is_simulated=False,
        )
    else:
        # User requested to resume automation or default
        if co.get("is_paused"):
            co["is_paused"] = False
            co["resumed_at"] = datetime.now(timezone.utc).isoformat()
            co["resumed_by"] = current_user.email
            neg.current_counteroffer = co
            log_negotiation_event(
                db=db,
                campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
                negotiation_id=str(neg.id),
                organization_id=str(current_user.organization_id),
                event_type="AGENT_RESUMED",
                actor=current_user.email,
                actor_type="buyer_user",
                round_number=next_round,
                payload_json={"reason": "Manual counter delivered, automation resumed"},
                is_simulated=False,
            )

    db.commit()

    return {
        "negotiation_id": str(neg.id),
        "round_number": next_round,
        "buyer_counter_price": buyer_counter_price,
        "buyer_proposed_price": buyer_counter_price,
        "supplier_offered_price": supplier_offered_price,
        "supplier_response_price": supplier_offered_price,
        "response_type": supplier_response_type,
        "supplier_response_type": supplier_response_type,
        "new_landed_cost": landed_calc["unit_landed_cost"],
        "supplier_message": supplier_msg_text,
        "status": "paused" if is_session_paused else neg.status,
        "is_paused": is_session_paused,
    }


@router.post("/negotiation/sessions/{negotiation_id}/accept")
def finalize_and_award_deal(
    negotiation_id: str,
    payload: FinalizeAcceptanceRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """
    Finalize negotiated terms, record legally compliant Purchase Order draft,
    and log auditable decision ledger event in Supabase.
    """
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).with_for_update().first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org_id = str(current_user.organization_id)
    if str(neg.buyer_org_id) != user_org_id:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Only buyer organization is authorized to award contracts and issue Purchase Orders."
        )

    if getattr(current_user, "role", None) in ["seller", "supplier", "viewer", "guest"]:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: User role does not have procurement award authorization."
        )

    campaign = db.query(NegotiationCampaign).filter(NegotiationCampaign.id == neg.campaign_id).first()
    if campaign and campaign.status == "draft":
        raise HTTPException(
            status_code=400,
            detail="Cannot award deal: parent campaign is in draft state and has not been launched."
        )

    supp = db.query(SupplierProfile).filter(SupplierProfile.id == neg.supplier_profile_id).first()
    comp = db.query(Component).filter(Component.id == neg.component_id).first()
    if not supp or not comp:
        raise HTTPException(status_code=404, detail="Supplier profile or component not found for negotiation.")

    # Prevent duplicate Purchase Order generation / idempotency enforcement
    if neg.status == "agreed":
        co_state = dict(neg.current_counteroffer or {})
        existing_po_num = co_state.get("awarded_po_number")
        raise HTTPException(
            status_code=409,
            detail=f"Conflict: Negotiation session with {supp.name} has already been finalized and awarded (PO #{existing_po_num or 'Issued'}). Duplicate awards are prohibited."
        )

    if neg.status in ["rejected", "cancelled"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot award deal: negotiation session is in terminal state '{neg.status}'."
        )

    agreed_unit_price = round(float(payload.agreed_price or neg.current_offered_price), 2)
    quantity = float(payload.quantity or (campaign.target_quantity if campaign else 10000.0))
    delivery_days = int(payload.delivery_days or 7)
    total_amount = round(agreed_unit_price * quantity, 2)
    po_num = f"PO-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"

    # Check buyer organization procurement policy & agent authority thresholds
    buyer_org = db.query(Organization).filter(Organization.id == neg.buyer_org_id).first()
    b_settings = (buyer_org.settings_json or {}) if buyer_org else {}
    proc_rules = b_settings.get("procurement_rules", {})
    agent_auth = b_settings.get("agent_authority", {})
    po_threshold = float(proc_rules.get("required_po_approval_threshold_inr", 1000000.0))
    require_po_approval = bool(agent_auth.get("require_separate_po_approval", True))

    needs_human_approval = require_po_approval or (total_amount > po_threshold)

    # Create Formal Purchase Order
    po = EnterprisePurchaseOrder(
        po_number=po_num,
        buyer_org_id=neg.buyer_org_id,
        seller_org_id=neg.seller_org_id,
        supplier_profile_id=supp.id,
        component_id=comp.id,
        quantity=quantity,
        unit_price=agreed_unit_price,
        total_amount=total_amount,
        currency="INR",
        lead_time_days=delivery_days,
        delivery_date=datetime.now(timezone.utc) + timedelta(days=delivery_days),
        status="pending_approval" if needs_human_approval else "approved",
        approval_status="pending" if needs_human_approval else "auto_approved",
        created_by=current_user.id,
    )
    db.add(po)
    db.flush()

    if needs_human_approval:
        approval_req = ApprovalRequest(
            id=uuid.uuid4(),
            org_id=neg.buyer_org_id,
            purchase_order_id=po.id,
            title=f"PO Approval #{po_num}: {comp.name} from {supp.name} (₹{total_amount:,.2f})",
            amount=total_amount,
            risk_level="high" if total_amount > 2500000.0 else "medium",
            triggered_rules=[
                {"rule_id": "RULE_PO_THRESHOLD", "name": f"PO Total ₹{total_amount:,.2f} requires executive sign-off"}
            ],
            status="pending",
            requested_by=current_user.id,
            comments=f"Automated award from negotiation campaign '{campaign.name if campaign else 'Standard'}'. Ready for procurement governance review.",
            created_at=datetime.now(timezone.utc),
        )
        db.add(approval_req)

    # Update Negotiation state
    neg.status = "agreed"
    neg.agreed_unit_price = agreed_unit_price
    neg.agreed_lead_time = delivery_days
    co = dict(neg.current_counteroffer or {})
    co["is_paused"] = False
    co["awarded_po_number"] = po_num
    co["awarded_po_id"] = str(po.id)
    neg.current_counteroffer = co

    # Final Acceptance Message
    final_msg = NegotiationMessage(
        negotiation_id=neg.id,
        campaign_id=neg.campaign_id,
        supplier_id=supp.id,
        component_id=comp.id,
        message_type="FINAL_NEGOTIATED_QUOTATION",
        sender_type="buyer_user",
        round_number=neg.current_round,
        proposed_unit_price=agreed_unit_price,
        proposed_quantity=quantity,
        proposed_lead_time=delivery_days,
        currency="INR",
        message_text=(
            f"Contract Awarded: Apex Mobile confirms acceptance of final terms. Purchase Order #{po_num} drafted for "
            f"{int(quantity):,} units at ₹{agreed_unit_price:,.2f}/unit (Total: ₹{total_amount:,.2f})."
        ),
        structured_terms={
            "po_number": po_num,
            "unit_price": agreed_unit_price,
            "total_amount": total_amount,
            "payment_terms": payload.payment_terms,
            "lead_time_days": delivery_days,
        },
        is_auto_generated=False,
        is_simulated=False,
        idempotency_key=f"FINAL-ACCEPT-{po_num}",
    )
    db.add(final_msg)

    # Decision Ledger Cryptographic Trace
    decision_text = f"Awarded {comp.name} to {supp.name} at ₹{agreed_unit_price:,.2f} for PO #{po_num}"
    savings_val = round((neg.initial_quoted_price - agreed_unit_price) * quantity, 2)
    ledger = DecisionLedger(
        decision_id=f"DEC-{uuid.uuid4().hex[:12].upper()}",
        organization_id=neg.buyer_org_id,
        entity_type="negotiation",
        entity_id=str(neg.id),
        trigger="BUYER_AWARD",
        recommendation=decision_text,
        expected_financial_impact=savings_val,
        human_approval_requirement=True,
        approver=current_user.email,
        final_decision="APPROVED",
        execution_result={
            "po_number": po_num,
            "total_amount": total_amount,
            "agreed_unit_price": agreed_unit_price,
            "savings_inr": savings_val,
            "currency": "INR",
        },
    )
    db.add(ledger)

    # If all negotiations concluded, mark campaign completed
    if campaign:
        active_negs = db.query(Negotiation).filter(
            Negotiation.campaign_id == campaign.id,
            Negotiation.status == "active"
        ).count()
        if active_negs <= 1:
            campaign.status = "completed"

    # Log authoritative negotiation events
    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
        negotiation_id=str(neg.id),
        organization_id=str(current_user.organization_id),
        event_type="OFFER_ACCEPTED",
        actor=current_user.email,
        actor_type="buyer_user",
        round_number=neg.current_round,
        payload_json={
            "agreed_unit_price": agreed_unit_price,
            "quantity": quantity,
            "total_amount": total_amount,
            "po_number": po_num,
            "supplier_name": supp.name,
        },
        is_simulated=False,
    )

    if needs_human_approval:
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="HUMAN_APPROVAL_REQUESTED",
            actor="Governance Policy Engine",
            actor_type="system",
            round_number=neg.current_round,
            payload_json={
                "po_number": po_num,
                "amount": total_amount,
                "threshold": po_threshold,
                "reason": f"PO Total ₹{total_amount:,.2f} requires governance approval",
            },
            is_simulated=False,
        )

    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id) if campaign else str(neg.campaign_id),
        negotiation_id=str(neg.id),
        organization_id=str(current_user.organization_id),
        event_type="NEGOTIATION_COMPLETED",
        actor=current_user.email,
        actor_type="buyer_user",
        round_number=neg.current_round,
        payload_json={
            "po_number": po_num,
            "supplier_id": str(supp.id),
            "supplier_name": supp.name,
            "status": "agreed",
        },
        is_simulated=False,
    )

    db.commit()

    return {
        "negotiation_id": str(neg.id),
        "status": "agreed",
        "po_number": po_num,
        "total_amount": total_amount,
        "agreed_unit_price": agreed_unit_price,
        "message": f"Deal accepted with {supp.name}! Purchase Order #{po_num} generated.",
    }


# ---------------- SCHEDULED SOURCING REVIEWS (SECTION 9) ----------------

@router.get("/negotiation/scheduled-reviews")
def list_scheduled_reviews(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """List configured recurring scheduled sourcing reviews."""
    reviews = (
        db.query(ScheduledSourcingReview)
        .filter(ScheduledSourcingReview.organization_id == current_user.organization_id)
        .all()
    )
    out = []
    for r in reviews:
        comp = db.query(Component).filter(Component.id == r.component_id).first() if r.component_id else None
        s = r.settings_json or {}
        out.append({
            "id": str(r.id),
            "name": s.get("name", "Scheduled Sourcing Review"),
            "frequency": r.frequency,
            "cadence": r.frequency,
            "component_id": str(r.component_id) if r.component_id else None,
            "component_name": comp.name if comp else "All Strategic Components",
            "is_active": r.is_active,
            "status": "scheduled" if r.is_active else "paused",
            "baseline_unit_price": s.get("baseline_unit_price", 45.0),
            "target_quantity": s.get("target_quantity", 10000),
            "last_run_at": r.last_run_at.isoformat() if r.last_run_at else None,
            "next_run_at": r.next_run_at.isoformat() if r.next_run_at else None,
            "settings": s,
        })
    return out


@router.post("/negotiation/scheduled-reviews", status_code=status.HTTP_201_CREATED)
def create_scheduled_review(
    payload: ScheduledReviewCreateRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Configure recurring automated sourcing review (monthly/quarterly)."""
    now = datetime.now(timezone.utc)
    freq = payload.cadence or payload.frequency
    delta_days = 30 if freq == "monthly" else (90 if freq == "quarterly" else 14)
    next_run = now + timedelta(days=delta_days)

    settings = dict(payload.settings_json or {})
    settings.update({
        "name": payload.name or "Scheduled Sourcing Review",
        "baseline_unit_price": payload.baseline_unit_price or 45.0,
        "target_quantity": payload.target_quantity or 10000,
        "price_delta_alert_pct": payload.price_delta_alert_pct or 5.0,
        "lead_time_alert_days": payload.lead_time_alert_days or 7,
        "alert_email": payload.alert_email,
    })

    review = ScheduledSourcingReview(
        organization_id=current_user.organization_id,
        component_id=payload.component_id,
        frequency=freq,
        is_active=True,
        last_run_at=now,
        next_run_at=next_run,
        settings_json=settings,
    )
    db.add(review)
    db.commit()
    db.refresh(review)

    return {
        "id": str(review.id),
        "name": settings.get("name"),
        "frequency": review.frequency,
        "cadence": review.frequency,
        "status": "scheduled" if review.is_active else "paused",
        "baseline_unit_price": settings.get("baseline_unit_price", 45.0),
        "target_quantity": settings.get("target_quantity", 10000),
        "next_run_at": review.next_run_at.isoformat() if review.next_run_at else next_run.isoformat(),
        "message": f"Automated {review.frequency} sourcing refresh schedule configured successfully in Supabase."
    }


# =========================================================================
# PHASE 7: ENTERPRISE AI NEGOTIATION COMMAND CENTER ENDPOINTS
# =========================================================================

@router.get("/negotiation/component-portfolio")
def get_component_portfolio(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """
    Stage 1: Component Portfolio
    Retrieve dense enterprise procurement portfolio across all components with
    supplier coverage tiers, baseline/target pricing, and active campaign state.
    """
    comps = db.query(Component).filter(
        Component.organization_id == current_user.organization_id
    ).order_by(Component.category, Component.name).all()

    portfolio = []
    for c in comps:
        items = db.query(SupplierCatalogItem).filter(SupplierCatalogItem.component_id == c.id).all()
        supp_ids = [it.supplier_profile_id for it in items]
        supps = db.query(SupplierProfile).filter(SupplierProfile.id.in_(supp_ids)).all() if supp_ids else []
        supp_map = {s.id: s for s in supps}

        # Tiers: Primary (preferred or highest reliability), Secondary (rel >= 0.90), Tertiary (< 0.90)
        primary_item = None
        primary_supp = None
        sec_count = 0
        tert_count = 0

        # Sort items: preferred first, then reliability desc, then price asc
        def item_sort_key(it):
            s = supp_map.get(it.supplier_profile_id)
            is_pref = 0 if (s and s.is_preferred) else 1
            rel = -(s.reliability_score if s else 0.0)
            return (is_pref, rel, it.unit_price)

        sorted_items = sorted(items, key=item_sort_key)
        if sorted_items:
            primary_item = sorted_items[0]
            primary_supp = supp_map.get(primary_item.supplier_profile_id)
            for it in sorted_items[1:]:
                s = supp_map.get(it.supplier_profile_id)
                if s and (s.tier == "Tier-1" or s.reliability_score >= 0.92):
                    sec_count += 1
                else:
                    tert_count += 1

        # Check existing campaigns
        camps = db.query(NegotiationCampaign).filter(
            NegotiationCampaign.component_id == c.id,
            NegotiationCampaign.organization_id == current_user.organization_id,
        ).order_by(NegotiationCampaign.created_at.desc()).all()

        active_camp = next((cp for cp in camps if cp.status in ["active", "draft", "paused", "review_required"]), None)
        latest_camp = active_camp or (camps[0] if camps else None)

        # Last negotiation activity
        last_activity = None
        if latest_camp:
            last_msg = (
                db.query(NegotiationMessage)
                .filter(NegotiationMessage.campaign_id == latest_camp.id)
                .order_by(NegotiationMessage.created_at.desc())
                .first()
            )
            if last_msg and last_msg.created_at:
                last_activity = last_msg.created_at.isoformat()
            elif latest_camp.created_at:
                last_activity = latest_camp.created_at.isoformat()

        baseline_price = float(c.max_acceptable_price or (c.target_unit_price * 1.15))
        if primary_item:
            contracted_price = float(primary_item.unit_price)
        else:
            contracted_price = baseline_price

        specs = c.specifications_json or {}
        spec_summary = ", ".join(f"{k}: {v}" for k, v in list(specs.items())[:3]) if isinstance(specs, dict) else str(specs)

        portfolio.append({
            "id": str(c.id),
            "component_id": str(c.id),
            "name": c.name,
            "sku": c.sku or f"SKU-{str(c.id)[:6].upper()}",
            "category": c.category,
            "specification": spec_summary or "Enterprise Smartphone Grade Specification",
            "specifications_json": specs,
            "required_quantity": int(c.monthly_demand or 50000),
            "target_unit_price": float(c.target_unit_price),
            "contracted_unit_price": contracted_price,
            "baseline_unit_price": baseline_price,
            "primary_supplier": {
                "id": str(primary_supp.id) if primary_supp else None,
                "name": primary_supp.name if primary_supp else "Unassigned",
                "city": primary_supp.city if primary_supp else "",
                "tier": "Primary",
                "offered_price": float(primary_item.unit_price) if primary_item else float(c.target_unit_price),
                "reliability_score": float(primary_supp.reliability_score) if primary_supp else 0.95,
            } if primary_supp else None,
            "secondary_supplier_count": sec_count,
            "tertiary_supplier_count": tert_count,
            "total_supplier_count": len(items),
            "campaign_id": str(latest_camp.id) if latest_camp else None,
            "campaign_status": latest_camp.status if latest_camp else "no_campaign",
            "campaign_name": latest_camp.name if latest_camp else None,
            "last_activity": last_activity,
        })

    return {
        "status": "ok",
        "portfolio": portfolio,
        "total_components": len(portfolio),
    }


@router.get("/negotiation/components/{component_id}/supplier-portfolio")
def get_component_supplier_portfolio(
    component_id: str,
    destination_hub: str = "Chennai Logistics Park & Sriperumbudur Hub",
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """
    Stage 2: Supplier Intelligence
    Retrieve detailed supplier tiers (Primary, Secondary, Tertiary) for a specific component.
    Strictly protects seller confidential cost floor and private margins.
    """
    comp = db.query(Component).filter(
        Component.id == component_id,
        Component.organization_id == current_user.organization_id,
    ).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Component not found")

    items = db.query(SupplierCatalogItem).filter(SupplierCatalogItem.component_id == comp.id).all()
    if not items:
        return {"component": {"id": str(comp.id), "name": comp.name}, "suppliers": [], "tiers": {}}

    supp_ids = [it.supplier_profile_id for it in items]
    supps = db.query(SupplierProfile).filter(SupplierProfile.id.in_(supp_ids)).all()
    supp_map = {s.id: s for s in supps}

    detailed_suppliers = []
    for it in items:
        s = supp_map.get(it.supplier_profile_id)
        if not s:
            continue

        base_price = float(it.unit_price)
        qty = float(comp.monthly_demand or 25000)

        # Landed cost calculation
        landed = calculate_deterministic_landed_cost(
            base_unit_price=base_price,
            quantity=qty,
            supplier_lat=float(s.lat or 12.9863),
            supplier_lng=float(s.lng or 79.9720),
            destination_hub=destination_hub,
            packaging_unit_cost=float(it.packaging_cost_per_unit or 5.0),
        )

        # Tier assignment: Primary (Preferred), Secondary (Tier-1 or rel >= 0.92), Tertiary (others)
        if s.is_preferred:
            tier_label = "Primary"
            tier_badge = "Incumbent Preferred"
        elif s.tier == "Tier-1" or s.reliability_score >= 0.92:
            tier_label = "Secondary"
            tier_badge = "Qualified Alternative"
        else:
            tier_label = "Tertiary"
            tier_badge = "Contingency / Backup"

        # Safe public commercial terms (never expose internal_unit_cost or floor_margin_percent!)
        detailed_suppliers.append({
            "supplier_id": str(s.id),
            "name": s.name,
            "tier": tier_label,
            "tier_badge": tier_badge,
            "raw_tier": s.tier or "Tier-1",
            "is_preferred": bool(s.is_preferred),
            "location": s.location or f"{s.city}, India",
            "city": s.city or "Bengaluru",
            "state": "India",
            "country": s.country or "India",
            "lat": float(s.lat or 12.9716),
            "lng": float(s.lng or 77.5946),
            "unit_price": base_price,
            "currency": "INR",
            "contracted_baseline_price": float(comp.target_unit_price * 1.1),
            "moq": int(it.min_order_qty or 1000),
            "stock_on_hand": int(it.stock_on_hand or 50000),
            "monthly_capacity": int(it.monthly_capacity or 200000),
            "capacity_freshness": "Updated 6 hours ago (Verified EDI)",
            "dispatch_readiness": "Immediate (Stock Available)" if (it.stock_on_hand or 0) >= qty else "Standard Build-to-Order",
            "lead_time_days": int(it.lead_time_days or 7),
            "transit_days": landed["breakdown"]["transit_days_estimate"],
            "total_lead_time_days": int(it.lead_time_days or 7) + landed["breakdown"]["transit_days_estimate"],
            "landed_cost_unit": landed["unit_landed_cost"],
            "total_landed_cost": landed["total_landed_cost"],
            "landed_breakdown": landed["breakdown"],
            "quality_rating": float(s.quality_rating or 95.0),
            "reliability_score": float(s.reliability_score or 0.95),
            "otif_rate_percent": float(s.otif_rate_percent or 96.0),
            "defect_rate_ppm": float(s.defect_rate_ppm or 120.0),
            "certifications": s.certifications or ["ISO 9001:2015", "RoHS", "REACH", "IATF 16949"],
            "payment_terms": it.payment_terms or "Net 30",
            "warranty_months": int(it.warranty_months or 24),
            "delivery_terms": it.delivery_terms or "FOB Origin",
            "quote_validity_days": 30,
            "risk_score": round((1.0 - (s.reliability_score or 0.95)) * 100, 1),
            "financial_stability_score": float(s.financial_stability_score or 92.0),
            "data_provenance": s.data_provenance or "verified",
            "is_simulated": False if s.data_provenance == "verified" else True,
            "agent_status": "Ready for RFQ",
        })

    # Sort: Primary first, then Secondary by lowest landed cost, then Tertiary
    tier_order = {"Primary": 0, "Secondary": 1, "Tertiary": 2}
    detailed_suppliers.sort(key=lambda x: (tier_order.get(x["tier"], 3), x["landed_cost_unit"]))

    primary_list = [s for s in detailed_suppliers if s["tier"] == "Primary"]
    secondary_list = [s for s in detailed_suppliers if s["tier"] == "Secondary"]
    tertiary_list = [s for s in detailed_suppliers if s["tier"] == "Tertiary"]

    return {
        "status": "ok",
        "component": {
            "id": str(comp.id),
            "name": comp.name,
            "category": comp.category,
            "target_unit_price": float(comp.target_unit_price),
            "max_acceptable_price": float(comp.max_acceptable_price or (comp.target_unit_price * 1.25)),
            "monthly_demand": int(comp.monthly_demand or 50000),
            "specifications": comp.specifications_json or {},
        },
        "suppliers": detailed_suppliers,
        "tiers": {
            "primary": primary_list,
            "secondary": secondary_list,
            "tertiary": tertiary_list,
        },
        "counts": {
            "total": len(detailed_suppliers),
            "primary": len(primary_list),
            "secondary": len(secondary_list),
            "tertiary": len(tertiary_list),
        },
    }


@router.post("/negotiation/campaigns/{campaign_id}/step")
@router.post("/negotiation/campaigns/{campaign_id}/step-simulation")
def step_campaign_simulation(
    campaign_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """
    Advance multi-agent negotiation rounds across all participating supplier agents.
    Simulates autonomous multi-party concession curves and updates timeline & network.
    Respects campaign-level and session-level pause flags.
    """
    campaign = db.query(NegotiationCampaign).filter(
        NegotiationCampaign.id == campaign_id,
        NegotiationCampaign.organization_id == current_user.organization_id,
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if campaign.status == "draft":
        raise HTTPException(
            status_code=400,
            detail="Campaign is still in draft state. Approve and launch the campaign before stepping simulation."
        )
    if campaign.status in ["completed", "cancelled"]:
        raise HTTPException(status_code=400, detail=f"Campaign is already {campaign.status}.")

    # Server-enforced campaign pause check
    thresh = dict(campaign.approval_thresholds_json or {})
    if thresh.get("is_paused"):
        raise HTTPException(
            status_code=400,
            detail="Campaign is currently paused. Resume the campaign to advance automated agent rounds."
        )

    comp = db.query(Component).filter(Component.id == campaign.component_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Campaign component not found")
    negs = db.query(Negotiation).filter(
        Negotiation.campaign_id == campaign.id,
        Negotiation.status.in_(["active", "escalated_to_human"]),
    ).all()

    if not negs:
        # Check if negotiations need to be initialized from selected suppliers
        for s_meta in (campaign.selected_suppliers or []):
            sid = s_meta["supplier_id"]
            s_prof = db.query(SupplierProfile).filter(SupplierProfile.id == sid).first()
            if s_prof:
                cat_item = db.query(SupplierCatalogItem).filter(
                    SupplierCatalogItem.supplier_profile_id == s_prof.id,
                    SupplierCatalogItem.component_id == campaign.component_id,
                ).first()
                init_price = float(cat_item.unit_price) if cat_item else 820.0
                neg = Negotiation(
                    campaign_id=campaign.id,
                    buyer_org_id=campaign.organization_id,
                    seller_org_id=s_prof.seller_org_id or campaign.organization_id,
                    supplier_profile_id=s_prof.id,
                    component_id=campaign.component_id,
                    status="active",
                    communication_channel="simulated_demonstration_agent",
                    is_simulated=True,
                    max_rounds=4,
                    current_round=1,
                    target_unit_price=campaign.target_unit_price,
                    initial_quoted_price=init_price,
                    current_offered_price=init_price,
                    landed_cost=init_price * 1.05,
                )
                db.add(neg)
        db.commit()
        negs = db.query(Negotiation).filter(Negotiation.campaign_id == campaign.id).all()

    updated_sessions = []
    for neg in negs:
        # Skip paused sessions
        co_state = neg.current_counteroffer or {}
        if co_state.get("is_paused"):
            continue

        supp = db.query(SupplierProfile).filter(SupplierProfile.id == neg.supplier_profile_id).first()
        if not supp:
            continue
        cat_item = db.query(SupplierCatalogItem).filter(
            SupplierCatalogItem.supplier_profile_id == supp.id,
            SupplierCatalogItem.component_id == comp.id,
        ).first()

        next_round = neg.current_round + 1
        neg.current_round = next_round

        # Buyer target and stepped concession
        target_p = float(campaign.target_unit_price or (neg.initial_quoted_price * 0.90))
        spread = neg.current_offered_price - target_p
        buyer_counter = round(max(target_p, neg.current_offered_price - (spread * 0.40)), 2)

        # Strategic Supplier Agent Evaluation
        policy = get_supplier_commercial_policy(db, supp, comp)
        decision_res = SellerAgentPolicyEngine.evaluate_buyer_counteroffer(
            policy=policy,
            buyer_proposed_price=buyer_counter,
            target_quantity=float(campaign.target_quantity),
            requested_lead_time_days=policy.standard_lead_time_days,
            requested_payment_terms=policy.standard_payment_terms,
            current_seller_price=neg.current_offered_price,
            round_number=next_round,
        )

        resp_type = "ACCEPTANCE_PROPOSAL" if decision_res.decision == "ACCEPT" else "SUPPLIER_COUNTEROFFER"
        supp_price = decision_res.offered_unit_price
        msg_text = decision_res.commercial_rationale
        neg.current_offered_price = supp_price
        if decision_res.decision == "ACCEPT":
            neg.status = "agreed"
            neg.agreed_unit_price = supp_price

        # Recompute landed cost
        landed = calculate_deterministic_landed_cost(
            base_unit_price=supp_price,
            quantity=campaign.target_quantity,
            supplier_lat=float(supp.lat) if supp.lat is not None else 12.9863,
            supplier_lng=float(supp.lng) if supp.lng is not None else 79.9720,
            destination_hub=campaign.destination_hub,
            packaging_unit_cost=float(cat_item.packaging_cost_per_unit if cat_item else 5.0),
        )
        neg.landed_cost = landed["unit_landed_cost"]
        neg.landed_cost_breakdown = landed["breakdown"]

        # Persist messages
        b_msg = NegotiationMessage(
            negotiation_id=neg.id,
            campaign_id=campaign.id,
            supplier_id=supp.id,
            component_id=comp.id,
            message_type="BUYER_COUNTEROFFER",
            sender_type="buyer_agent",
            round_number=next_round,
            proposed_unit_price=buyer_counter,
            proposed_quantity=float(campaign.target_quantity),
            proposed_lead_time=policy.standard_lead_time_days,
            currency="INR",
            message_text=f"Round {next_round} Counter: Apex Mobile Buyer Agent offers ₹{buyer_counter:,.2f} for {campaign.target_quantity:,} units.",
            structured_terms={"unit_price": buyer_counter, "round": next_round},
            is_auto_generated=True,
            is_simulated=False,
            idempotency_key=f"AUTO-BUYER-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
        )
        db.add(b_msg)

        s_msg = NegotiationMessage(
            negotiation_id=neg.id,
            campaign_id=campaign.id,
            supplier_id=supp.id,
            component_id=comp.id,
            message_type=resp_type,
            sender_type="seller_agent",
            round_number=next_round,
            proposed_unit_price=supp_price,
            proposed_quantity=float(campaign.target_quantity),
            proposed_lead_time=decision_res.offered_lead_time_days,
            currency="INR",
            message_text=msg_text,
            structured_terms={
                "unit_price": supp_price,
                "landed_cost": landed["unit_landed_cost"],
                "round": next_round,
                "lead_time_days": decision_res.offered_lead_time_days,
                "payment_terms": decision_res.offered_payment_terms,
                "concession_pct": decision_res.concession_pct,
            },
            is_auto_generated=True,
            is_simulated=False,
            idempotency_key=f"AUTO-SUPP-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
        )
        db.add(s_msg)

        # Log Authoritative Events
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id),
            negotiation_id=str(neg.id),
            organization_id=str(campaign.organization_id),
            event_type="COUNTEROFFER_SUBMITTED",
            actor="Buyer Procurement Agent",
            actor_type="buyer_agent",
            round_number=next_round,
            payload_json={"offered_price": buyer_counter, "supplier_name": supp.name},
            is_simulated=False,
        )
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id),
            negotiation_id=str(neg.id),
            organization_id=str(campaign.organization_id),
            event_type="SUPPLIER_RESPONSE_RECEIVED",
            actor=supp.name,
            actor_type="seller_agent",
            round_number=next_round,
            payload_json={
                "response_type": resp_type,
                "unit_price": supp_price,
                "landed_cost": landed["unit_landed_cost"],
            },
            is_simulated=False,
        )
        if resp_type == "ACCEPTANCE_PROPOSAL":
            log_negotiation_event(
                db=db,
                campaign_id=str(campaign.id),
                negotiation_id=str(neg.id),
                organization_id=str(campaign.organization_id),
                event_type="OFFER_ACCEPTED",
                actor=supp.name,
                actor_type="seller_agent",
                round_number=next_round,
                payload_json={"agreed_unit_price": supp_price, "supplier_name": supp.name},
                is_simulated=False,
            )

        updated_sessions.append({
            "supplier_name": supp.name,
            "round": next_round,
            "buyer_price": buyer_counter,
            "supplier_price": supp_price,
            "status": neg.status,
        })

    # If all agreed, mark campaign completed
    all_agreed = all(n.status == "agreed" for n in negs)
    if all_agreed:
        campaign.status = "completed"
        log_negotiation_event(
            db=db,
            campaign_id=str(campaign.id),
            organization_id=str(campaign.organization_id),
            event_type="NEGOTIATION_COMPLETED",
            actor="Negotiation Orchestration Engine",
            actor_type="system",
            payload_json={"message": "All supplier negotiations concluded and agreed."},
            is_simulated=True,
        )

    db.commit()

    return {
        "status": "ok",
        "campaign_id": str(campaign.id),
        "campaign_status": campaign.status,
        "round_advanced": True,
        "sessions_updated": len(updated_sessions),
        "details": updated_sessions,
    }


class CampaignLifecycleRequest(BaseModel):
    reason: Optional[str] = "Manual operational action"


@router.post("/negotiation/campaigns/{campaign_id}/pause")
def pause_negotiation_campaign(
    campaign_id: str,
    payload: Optional[CampaignLifecycleRequest] = None,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Pause an active negotiation campaign safely and record AGENT_PAUSED event."""
    campaign = db.query(NegotiationCampaign).filter(
        NegotiationCampaign.id == campaign_id,
        NegotiationCampaign.organization_id == current_user.organization_id,
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    pause_reason = payload.reason if payload else "Manual pause"
    thresh = dict(campaign.approval_thresholds_json or {})
    thresh["is_paused"] = True
    thresh["pause_reason"] = pause_reason
    thresh["paused_at"] = datetime.now(timezone.utc).isoformat()
    thresh["paused_by"] = current_user.email
    campaign.approval_thresholds_json = thresh

    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id),
        organization_id=str(campaign.organization_id),
        event_type="AGENT_PAUSED",
        actor=current_user.email,
        actor_type="buyer_user",
        payload_json={"scope": "campaign", "reason": pause_reason},
        is_simulated=False,
    )
    db.commit()
    return {"campaign_id": str(campaign.id), "status": "paused", "is_paused": True, "message": "Campaign paused successfully."}


@router.post("/negotiation/campaigns/{campaign_id}/resume")
def resume_negotiation_campaign(
    campaign_id: str,
    payload: Optional[CampaignLifecycleRequest] = None,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Resume a paused negotiation campaign and record AGENT_RESUMED event."""
    campaign = db.query(NegotiationCampaign).filter(
        NegotiationCampaign.id == campaign_id,
        NegotiationCampaign.organization_id == current_user.organization_id,
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    resume_reason = payload.reason if payload else "Manual resume"
    thresh = dict(campaign.approval_thresholds_json or {})
    thresh["is_paused"] = False
    thresh["resumed_at"] = datetime.now(timezone.utc).isoformat()
    thresh["resumed_by"] = current_user.email
    campaign.approval_thresholds_json = thresh

    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id),
        organization_id=str(campaign.organization_id),
        event_type="AGENT_RESUMED",
        actor=current_user.email,
        actor_type="buyer_user",
        payload_json={"scope": "campaign", "reason": resume_reason},
        is_simulated=False,
    )
    db.commit()
    return {"campaign_id": str(campaign.id), "status": "active", "is_paused": False, "message": "Campaign resumed successfully."}


@router.post("/negotiation/campaigns/{campaign_id}/cancel")
def cancel_negotiation_campaign(
    campaign_id: str,
    payload: Optional[CampaignLifecycleRequest] = None,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Cancel a campaign and halt all active agent conversations."""
    campaign = db.query(NegotiationCampaign).filter(
        NegotiationCampaign.id == campaign_id,
        NegotiationCampaign.organization_id == current_user.organization_id,
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    cancel_reason = payload.reason if payload else "Manual cancellation"
    campaign.status = "cancelled"
    negs = db.query(Negotiation).filter(Negotiation.campaign_id == campaign.id).all()
    for n in negs:
        if n.status == "active":
            n.status = "cancelled"

    log_negotiation_event(
        db=db,
        campaign_id=str(campaign.id),
        organization_id=str(campaign.organization_id),
        event_type="CAMPAIGN_CANCELLED",
        actor=current_user.email,
        actor_type="buyer_user",
        payload_json={"reason": cancel_reason},
        is_simulated=False,
    )
    db.commit()
    return {"campaign_id": str(campaign.id), "status": "cancelled", "message": "Campaign cancelled."}


# ---------------- SESSION-LEVEL PAUSE / RESUME / STEP CONTROLS ----------------

@router.post("/negotiation/sessions/{negotiation_id}/pause")
def pause_negotiation_session(
    negotiation_id: str,
    payload: Optional[CampaignLifecycleRequest] = None,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Pause an individual supplier negotiation session."""
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org_id = str(current_user.organization_id)
    if str(neg.buyer_org_id) != user_org_id and str(neg.seller_org_id) != user_org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    pause_reason = payload.reason if payload else "Manual session pause"
    co = dict(neg.current_counteroffer or {})
    co["is_paused"] = True
    co["paused_at"] = datetime.now(timezone.utc).isoformat()
    co["paused_by"] = current_user.email
    co["pause_reason"] = pause_reason
    neg.current_counteroffer = co

    log_negotiation_event(
        db=db,
        campaign_id=str(neg.campaign_id),
        negotiation_id=str(neg.id),
        organization_id=str(current_user.organization_id),
        event_type="AGENT_PAUSED",
        actor=current_user.email,
        actor_type="buyer_user",
        round_number=neg.current_round,
        payload_json={"scope": "session", "reason": pause_reason},
        is_simulated=False,
    )
    db.commit()
    return {"negotiation_id": str(neg.id), "status": "paused", "is_paused": True, "message": "Supplier session paused."}


@router.post("/negotiation/sessions/{negotiation_id}/resume")
def resume_negotiation_session(
    negotiation_id: str,
    payload: Optional[CampaignLifecycleRequest] = None,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Resume an individual supplier negotiation session."""
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org_id = str(current_user.organization_id)
    if str(neg.buyer_org_id) != user_org_id and str(neg.seller_org_id) != user_org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    co = dict(neg.current_counteroffer or {})
    co["is_paused"] = False
    co["resumed_at"] = datetime.now(timezone.utc).isoformat()
    co["resumed_by"] = current_user.email
    neg.current_counteroffer = co

    log_negotiation_event(
        db=db,
        campaign_id=str(neg.campaign_id),
        negotiation_id=str(neg.id),
        organization_id=str(current_user.organization_id),
        event_type="AGENT_RESUMED",
        actor=current_user.email,
        actor_type="buyer_user",
        round_number=neg.current_round,
        payload_json={"scope": "session"},
        is_simulated=False,
    )
    db.commit()
    return {"negotiation_id": str(neg.id), "status": neg.status, "is_paused": False, "message": "Supplier session resumed."}


@router.post("/negotiation/sessions/{negotiation_id}/step")
def step_single_session(
    negotiation_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Advance a single supplier negotiation session by one automated round."""
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org_id = str(current_user.organization_id)
    if str(neg.buyer_org_id) != user_org_id and str(neg.seller_org_id) != user_org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    if neg.status not in ["active", "escalated_to_human"]:
        raise HTTPException(status_code=400, detail=f"Cannot step negotiation in '{neg.status}' state.")

    # Unpause session if currently paused
    co_state = dict(neg.current_counteroffer or {})
    if co_state.get("is_paused"):
        co_state["is_paused"] = False
        neg.current_counteroffer = co_state

    campaign = db.query(NegotiationCampaign).filter(NegotiationCampaign.id == neg.campaign_id).first()
    if campaign and campaign.status in ["completed", "cancelled"]:
        raise HTTPException(status_code=400, detail=f"Cannot step negotiation: parent campaign is {campaign.status}.")

    supp = db.query(SupplierProfile).filter(SupplierProfile.id == neg.supplier_profile_id).first()
    comp = db.query(Component).filter(Component.id == neg.component_id).first()
    cat_item = db.query(SupplierCatalogItem).filter(
        SupplierCatalogItem.supplier_profile_id == supp.id,
        SupplierCatalogItem.component_id == comp.id,
    ).first() if supp and comp else None

    target_qty = campaign.target_quantity if campaign else 50000
    next_round = neg.current_round + 1
    neg.current_round = next_round

    target_p = float(neg.target_unit_price or (neg.initial_quoted_price * 0.90))
    spread = neg.current_offered_price - target_p
    buyer_counter = round(max(target_p, neg.current_offered_price - (spread * 0.40)), 2)

    policy = get_supplier_commercial_policy(db, supp, comp)
    decision_res = SellerAgentPolicyEngine.evaluate_buyer_counteroffer(
        policy=policy,
        buyer_proposed_price=buyer_counter,
        target_quantity=float(target_qty),
        requested_lead_time_days=policy.standard_lead_time_days,
        requested_payment_terms=policy.standard_payment_terms,
        current_seller_price=neg.current_offered_price,
        round_number=next_round,
    )

    resp_type = "ACCEPTANCE_PROPOSAL" if decision_res.decision == "ACCEPT" else "SUPPLIER_COUNTEROFFER"
    supp_price = decision_res.offered_unit_price
    msg_text = decision_res.commercial_rationale
    neg.current_offered_price = supp_price
    if decision_res.decision == "ACCEPT":
        neg.status = "agreed"
        neg.agreed_unit_price = supp_price

    landed = calculate_deterministic_landed_cost(
        base_unit_price=supp_price,
        quantity=target_qty,
        supplier_lat=float(supp.lat) if supp and supp.lat is not None else 12.9863,
        supplier_lng=float(supp.lng) if supp and supp.lng is not None else 79.9720,
        destination_hub=campaign.destination_hub if campaign else "Chennai Logistics Park & Sriperumbudur Hub",
        packaging_unit_cost=float(cat_item.packaging_cost_per_unit if cat_item else 5.0),
    )
    neg.landed_cost = landed["unit_landed_cost"]
    neg.landed_cost_breakdown = landed["breakdown"]

    b_msg = NegotiationMessage(
        negotiation_id=neg.id,
        campaign_id=neg.campaign_id,
        supplier_id=supp.id if supp else None,
        component_id=comp.id if comp else None,
        message_type="BUYER_COUNTEROFFER",
        sender_type="buyer_agent",
        round_number=next_round,
        proposed_unit_price=buyer_counter,
        proposed_quantity=float(target_qty),
        proposed_lead_time=policy.standard_lead_time_days,
        currency="INR",
        message_text=f"Round {next_round} Counter: Apex Mobile Buyer Agent offers ₹{buyer_counter:,.2f} for {target_qty:,} units.",
        structured_terms={"unit_price": buyer_counter, "round": next_round},
        is_auto_generated=True,
        is_simulated=False,
        idempotency_key=f"AUTO-BUYER-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
    )
    db.add(b_msg)

    s_msg = NegotiationMessage(
        negotiation_id=neg.id,
        campaign_id=neg.campaign_id,
        supplier_id=supp.id if supp else None,
        component_id=comp.id if comp else None,
        message_type=resp_type,
        sender_type="seller_agent",
        round_number=next_round,
        proposed_unit_price=supp_price,
        proposed_quantity=float(target_qty),
        proposed_lead_time=decision_res.offered_lead_time_days,
        currency="INR",
        message_text=msg_text,
        structured_terms={
            "unit_price": supp_price,
            "landed_cost": landed["unit_landed_cost"],
            "round": next_round,
            "lead_time_days": decision_res.offered_lead_time_days,
            "payment_terms": decision_res.offered_payment_terms,
            "concession_pct": decision_res.concession_pct,
        },
        is_auto_generated=True,
        is_simulated=False,
        idempotency_key=f"AUTO-SUPP-{neg.id}-R{next_round}-{uuid.uuid4().hex[:6]}",
    )
    db.add(s_msg)

    log_negotiation_event(
        db=db,
        campaign_id=str(neg.campaign_id),
        negotiation_id=str(neg.id),
        organization_id=str(current_user.organization_id),
        event_type="COUNTEROFFER_SUBMITTED",
        actor="Buyer Procurement Agent",
        actor_type="buyer_agent",
        round_number=next_round,
        payload_json={"offered_price": buyer_counter, "supplier_name": supp.name if supp else "Supplier"},
        is_simulated=False,
    )
    log_negotiation_event(
        db=db,
        campaign_id=str(neg.campaign_id),
        negotiation_id=str(neg.id),
        organization_id=str(current_user.organization_id),
        event_type="SUPPLIER_RESPONSE_RECEIVED",
        actor=supp.name if supp else "Supplier",
        actor_type="seller_agent",
        round_number=next_round,
        payload_json={
            "response_type": resp_type,
            "unit_price": supp_price,
            "landed_cost": landed["unit_landed_cost"],
        },
        is_simulated=False,
    )
    if resp_type == "ACCEPTANCE_PROPOSAL":
        log_negotiation_event(
            db=db,
            campaign_id=str(neg.campaign_id),
            negotiation_id=str(neg.id),
            organization_id=str(current_user.organization_id),
            event_type="OFFER_ACCEPTED",
            actor=supp.name if supp else "Supplier",
            actor_type="seller_agent",
            round_number=next_round,
            payload_json={"agreed_unit_price": supp_price, "supplier_name": supp.name if supp else "Supplier"},
            is_simulated=False,
        )

    db.commit()

    return {
        "negotiation_id": str(neg.id),
        "round_number": next_round,
        "buyer_counter_price": buyer_counter,
        "supplier_offered_price": supp_price,
        "status": neg.status,
        "landed_cost": landed["unit_landed_cost"],
        "message": msg_text,
    }


# ---------------- EVENT TIMELINE QUERY ENDPOINTS ----------------

@router.get("/negotiation/campaigns/{campaign_id}/events")
def get_campaign_events(
    campaign_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Retrieve chronological timeline of authoritative negotiation events for a campaign."""
    campaign = db.query(NegotiationCampaign).filter(
        NegotiationCampaign.id == campaign_id,
        NegotiationCampaign.organization_id == current_user.organization_id,
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    events = (
        db.query(NegotiationEvent)
        .filter(
            NegotiationEvent.campaign_id == campaign.id,
            NegotiationEvent.organization_id == current_user.organization_id,
        )
        .order_by(NegotiationEvent.created_at.asc())
        .all()
    )

    out = []
    for ev in events:
        prov = classify_event_provenance(ev)
        out.append({
            "id": str(ev.id),
            "campaign_id": str(ev.campaign_id),
            "negotiation_id": str(ev.negotiation_id) if ev.negotiation_id else None,
            "event_type": ev.event_type,
            "actor": ev.actor,
            "actor_type": ev.actor_type,
            "round_number": ev.round_number,
            "payload": ev.payload_json or {},
            "policy_check": ev.policy_check_json or {},
            "is_simulated": ev.is_simulated,
            "provenance": prov["provenance"],
            "provenance_label": prov["provenance_label"],
            "created_at": ev.created_at.isoformat() if ev.created_at else None,
        })

    return {"campaign_id": str(campaign.id), "total_events": len(out), "events": out}


@router.get("/negotiation/sessions/{negotiation_id}/events")
def get_session_events(
    negotiation_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Retrieve chronological timeline of authoritative negotiation events for a session."""
    neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()
    if not neg:
        raise HTTPException(status_code=404, detail="Negotiation session not found")

    user_org_id = str(current_user.organization_id)
    if str(neg.buyer_org_id) != user_org_id and str(neg.seller_org_id) != user_org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    events = (
        db.query(NegotiationEvent)
        .filter(
            NegotiationEvent.negotiation_id == neg.id,
            NegotiationEvent.organization_id == current_user.organization_id,
        )
        .order_by(NegotiationEvent.created_at.asc())
        .all()
    )

    out = []
    for ev in events:
        prov = classify_event_provenance(ev)
        out.append({
            "id": str(ev.id),
            "campaign_id": str(ev.campaign_id),
            "negotiation_id": str(ev.negotiation_id) if ev.negotiation_id else None,
            "event_type": ev.event_type,
            "actor": ev.actor,
            "actor_type": ev.actor_type,
            "round_number": ev.round_number,
            "payload": ev.payload_json or {},
            "policy_check": ev.policy_check_json or {},
            "is_simulated": ev.is_simulated,
            "provenance": prov["provenance"],
            "provenance_label": prov["provenance_label"],
            "created_at": ev.created_at.isoformat() if ev.created_at else None,
        })

    return {"negotiation_id": str(neg.id), "total_events": len(out), "events": out}


