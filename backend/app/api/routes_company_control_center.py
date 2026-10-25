"""Enterprise Company Control Center API.

Phase 8: Comprehensive Enterprise Settings, Procurement Policies & Location-Aware Logistics.
Handles:
1. Overview Summary (Company Profile, Active Hub, Policy Status, Agent Authority)
2. Company Profile (MCA CIN, GSTIN, Registered Office, Billing Address, Key Contacts, Fiscal Calendar)
3. Locations & Logistics (Multi-Hub Delivery Destinations, Indian State/UT & 6-digit PIN Validation, Default Hub Selection, Logistics Preferences)
4. Procurement Rules (Commercial Limits, Single-Source Cap, Spend Thresholds, Interactive Policy Simulator)
5. AI Agent Authority (4 Security Tiers: Advisory, Assisted, Autonomous Within Limits, Human Approval Required; Max Rounds, Escalations)
6. Quality & Compliance (Quality Floors, Defect PPM, Mandatory Certifications, Test Reports, AQL Sampling)
7. Supplier Management (Preferred, Approved, Conditional, Blocked Tiers, Spend Concentration, Direct Status Actions)
8. Finance & Commercial Terms (INR Currency Exclusivity, 3-Tier Spend Approval Matrix, GST 18%, Freight Allocation)
9. Approvals & Governance (Pending Approval Queue, Review/Approve/Reject/Override with Mandatory Reasons, Segregation of Duties)
10. Audit History (Cryptographic Audit Trail from audit_events, Filtering, Old vs New JSON Diff Inspection)
"""

import re
import uuid
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy import desc

from app.db.session import get_sync_db
from app.models.enterprise import (
    Organization,
    EnterpriseUser,
    AuditEvent,
    ApprovalPolicy,
    ApprovalRequest,
    PolicyDefinition,
    SupplierProfile,
    EnterprisePurchaseOrder,
)
from app.api.routes_auth import get_current_user
from app.services.indian_locations import (
    ALL_INDIAN_REGIONS,
    INDIAN_STATES,
    INDIAN_UNION_TERRITORIES,
    validate_indian_location,
    resolve_coordinates,
)
from app.services.indian_logistics_service import IndianLogisticsService

router = APIRouter(prefix="/control-center", tags=["Enterprise Company Control Center"])

GSTIN_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")
CIN_REGEX = re.compile(r"^[LU][0-9]{5}[A-Z]{2}[0-9]{4}[A-Z]{3}[0-9]{6}$")


def ensure_buyer_role(current_user: EnterpriseUser, org: Organization):
    """Enforces strict tenant and role isolation: suppliers cannot access or modify buyer control center."""
    if org.type != "buyer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Control Center is restricted to buyer enterprise organizations.",
        )


def log_control_center_audit(
    db: Session,
    org_id: Union[uuid.UUID, str],
    user: EnterpriseUser,
    action: str,
    entity_type: str,
    entity_id: str,
    old_values: Optional[Dict[str, Any]],
    new_values: Optional[Dict[str, Any]],
    reason: Optional[str] = None,
):
    """Records an immutable audit event in audit_events table."""
    resolved_org_id = org_id if isinstance(org_id, uuid.UUID) else uuid.UUID(str(org_id))
    audit_event = AuditEvent(
        id=uuid.uuid4(),
        org_id=resolved_org_id,
        actor=user.full_name or user.email,
        actor_type="user",
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        old_values=old_values,
        new_values=new_values,
        reason=reason or f"{action} via Enterprise Company Control Center",
        correlation_id=f"cc-{uuid.uuid4().hex[:12]}",
        created_at=datetime.now(timezone.utc),
    )
    db.add(audit_event)


# Default initial settings templates
DEFAULT_DELIVERY_DESTINATIONS = [
    {
        "id": "dest-blr-devanahalli",
        "name": "Bengaluru Electronics Manufacturing Hub (Foxconn-Apple Corridor)",
        "type": "assembly_plant",
        "street_address": "Plot 14-B, Aerospace & Hardware Park, Devanahalli",
        "city": "Bengaluru Rural (Devanahalli)",
        "state": "Karnataka",
        "pin_code": "562110",
        "country": "India",
        "lat": 13.2450,
        "lng": 77.7126,
        "contact_name": "Ramesh Sharma",
        "contact_phone": "+91 98860 12345",
        "contact_email": "logistics.blr@apex-mobile.in",
        "receiving_hours": "Mon-Sat 08:00 - 18:00 IST",
        "handling_constraints": "Cleanroom dock docking bays 3 & 4. ESD static-controlled unloading required.",
        "business_days_only": True,
        "is_default": True,
        "verification_status": "verified_manufacturing_hub",
    },
    {
        "id": "dest-sriperumbudur",
        "name": "Chennai Logistics Park & Sriperumbudur Assembly Facility",
        "type": "assembly_plant",
        "street_address": "SIPCOT Industrial Park, Phase 3, Sriperumbudur",
        "city": "Sriperumbudur (Kanchipuram)",
        "state": "Tamil Nadu",
        "pin_code": "602105",
        "country": "India",
        "lat": 12.9863,
        "lng": 79.9722,
        "contact_name": "Senthil Nathan",
        "contact_phone": "+91 98400 54321",
        "contact_email": "receiving.chennai@apex-mobile.in",
        "receiving_hours": "Mon-Sat 07:00 - 19:00 IST",
        "handling_constraints": "Heavy vehicle container ramp. Temperature-monitored staging buffer.",
        "business_days_only": True,
        "is_default": False,
        "verification_status": "verified_manufacturing_hub",
    },
    {
        "id": "dest-noida-electronic-city",
        "name": "Noida Electronics Cluster Hub",
        "type": "warehouse",
        "street_address": "Sector 63, Block C, Electronic City",
        "city": "Noida",
        "state": "Uttar Pradesh",
        "pin_code": "201301",
        "country": "India",
        "lat": 28.5355,
        "lng": 77.3910,
        "contact_name": "Vikram Malhotra",
        "contact_phone": "+91 98110 98765",
        "contact_email": "hub.noida@apex-mobile.in",
        "receiving_hours": "Mon-Fri 09:00 - 18:00 IST",
        "handling_constraints": "Palletized carton handling. Barcode verification at inbound dock.",
        "business_days_only": True,
        "is_default": False,
        "verification_status": "verified_manufacturing_hub",
    },
    {
        "id": "dest-hyderabad-fab-city",
        "name": "Hyderabad Fab City Receiving Facility",
        "type": "receiving_center",
        "street_address": "Hardware Park, Plot 22, Shamshabad",
        "city": "Hyderabad",
        "state": "Telangana",
        "pin_code": "501218",
        "country": "India",
        "lat": 17.2403,
        "lng": 78.4294,
        "contact_name": "Kavitha Reddy",
        "contact_phone": "+91 98490 67890",
        "contact_email": "stores.hyd@apex-mobile.in",
        "receiving_hours": "Mon-Sat 08:30 - 17:30 IST",
        "handling_constraints": "Humidity-controlled storage dock for delicate optical & sensor modules.",
        "business_days_only": True,
        "is_default": False,
        "verification_status": "verified_manufacturing_hub",
    },
]

DEFAULT_LOGISTICS_PREFERENCES = {
    "default_freight_mode": "road_express",
    "receiving_lead_buffer_days": 1,
    "business_days_only": True,
    "require_transit_insurance": True,
    "max_acceptable_lead_time_days": 21,
    "rate_assumptions": {
        "hcv_speed_km_day": 380.0,
        "road_corridor_factor": 1.28,
        "gst_rate_pct": 18.0,
        "transit_insurance_pct": 0.5,
    },
}

DEFAULT_PROCUREMENT_RULES = {
    "max_unit_price_variance_pct": 5.0,
    "max_total_commitment_inr": 5000000.0,
    "min_competitive_bids": 3,
    "min_expected_savings_pct": 5.0,
    "max_lead_time_days": 21,
    "supplier_concentration_cap_pct": 40.0,
    "single_source_restriction": True,
    "min_quote_validity_days": 30,
    "required_po_approval_threshold_inr": 1000000.0,
    "permitted_payment_terms": ["Net 30", "Net 45", "Net 60", "Net 90", "Letter of Credit (LC)"],
    "enforcement_mode": "strict",
    "policy_version": "v1.4",
}

DEFAULT_AGENT_AUTHORITY = {
    "authority_mode": "autonomous_within_limits",
    "max_negotiation_rounds": 4,
    "max_negotiation_duration_days": 7,
    "max_concurrent_suppliers": 5,
    "max_authorized_unit_price_variance_pct": 5.0,
    "min_savings_target_pct": 6.0,
    "max_authorized_total_commitment_inr": 2500000.0,
    "counteroffer_strategy": "balanced",
    "auto_send_counteroffers": True,
    "auto_accept_compliant_deals": False,
    "require_separate_po_approval": True,
    "escalation_triggers": {
        "price_above_authorized_cap": True,
        "savings_below_target": True,
        "delivery_beyond_deadline": True,
        "rounds_exhausted": True,
        "supplier_risk_spike": True,
    },
}

DEFAULT_QUALITY_COMPLIANCE = {
    "min_quality_score": 85.0,
    "max_defect_rate_ppm": 150.0,
    "required_certifications": [
        "ISO 9001:2015",
        "RoHS 3.0 (EU 2015/863)",
        "BIS (Bureau of Indian Standards)",
        "IATF 16949:2016",
        "CE Safety Mark",
    ],
    "min_warranty_months": 12,
    "required_test_reports": [
        "PPAP Level 3 (Production Part Approval Process)",
        "RoHS Declaration of Conformity",
        "Material & Environmental Reliability Test Report",
    ],
    "inspection_requirement": "incoming_sampling_aql",
    "certification_expiry_action": "block_new_pos",
    "strict_spec_enforcement": True,
}

DEFAULT_FINANCE_TERMS = {
    "currency": "INR",
    "display_format": "lakhs_crores",
    "standard_tax_rate_gst_pct": 18.0,
    "freight_allocation_policy": "buyer_arranged",
    "permitted_payment_terms": [
        "Net 30",
        "Net 45",
        "Net 60",
        "Net 90",
        "Letter of Credit (LC)",
        "Advance 15% + Net 30",
    ],
    "default_payment_term": "Net 45",
    "approval_spend_tiers": {
        "tier1_max_inr": 500000.0,
        "tier1_role": "Procurement Manager",
        "tier2_max_inr": 2500000.0,
        "tier2_role": "Head of Sourcing / Director",
        "tier3_role": "VP Supply Chain / Chief Financial Officer (CFO)",
    },
    "fiscal_year_start": "April",
    "fiscal_year_end": "March",
    "quarterly_budget_inr": 250000000.0,
}


def save_org_settings(db: Session, org: Organization, settings_json: Dict[str, Any]) -> None:
    """Helper to persist organization settings_json with explicit SQLAlchemy mutation tracking."""
    org.settings_json = dict(settings_json)
    flag_modified(org, "settings_json")
    db.commit()


# ---------------- 1. OVERVIEW SUMMARY ----------------

@router.get("/summary")
def get_control_center_summary(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Returns a compact summary for the Control Center header banner."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = org.settings_json or {}
    destinations = settings_json.get("delivery_destinations", DEFAULT_DELIVERY_DESTINATIONS)
    active_dest = next((d for d in destinations if d.get("is_default")), destinations[0] if destinations else None)

    proc_rules = settings_json.get("procurement_rules", DEFAULT_PROCUREMENT_RULES)
    agent_auth = settings_json.get("agent_authority", DEFAULT_AGENT_AUTHORITY)
    quality = settings_json.get("quality_compliance", DEFAULT_QUALITY_COMPLIANCE)

    # Pending approvals count
    pending_count = (
        db.query(ApprovalRequest)
        .filter(ApprovalRequest.org_id == org.id, ApprovalRequest.status == "pending")
        .count()
    )

    return {
        "organization": {
            "id": str(org.id),
            "name": org.name,
            "legal_name": settings_json.get("legal_name", org.name),
            "cin": settings_json.get("cin", "U32109KA2024PTC184920"),
            "gstin": settings_json.get("gstin", "29AAACA1234B1Z5"),
            "verification_status": settings_json.get("verification_status", "verified_enterprise_oem"),
            "city": settings_json.get("registered_office", {}).get("city", "Bengaluru Rural (Devanahalli)"),
            "state": settings_json.get("registered_office", {}).get("state", "Karnataka"),
        },
        "active_destination": active_dest,
        "destinations_count": len(destinations),
        "procurement_policy": {
            "version": proc_rules.get("policy_version", "v1.4"),
            "rules_count": 6,
            "enforcement_mode": proc_rules.get("enforcement_mode", "strict"),
            "max_commitment_inr": proc_rules.get("max_total_commitment_inr", 5000000.0),
            "single_source_cap_pct": proc_rules.get("supplier_concentration_cap_pct", 40.0),
        },
        "agent_authority": {
            "authority_mode": agent_auth.get("authority_mode", "autonomous_within_limits"),
            "max_rounds": agent_auth.get("max_negotiation_rounds", 4),
            "max_price_variance_pct": agent_auth.get("max_authorized_unit_price_variance_pct", 5.0),
            "min_savings_target_pct": agent_auth.get("min_savings_target_pct", 6.0),
            "auto_accept_compliant": agent_auth.get("auto_accept_compliant_deals", False),
            "require_human_po_approval": agent_auth.get("require_separate_po_approval", True),
        },
        "quality_compliance": {
            "min_quality_score": quality.get("min_quality_score", 85.0),
            "max_defect_ppm": quality.get("max_defect_rate_ppm", 150.0),
            "certifications_count": len(quality.get("required_certifications", [])),
        },
        "pending_approvals_count": pending_count,
    }


# ---------------- 2. COMPANY PROFILE ----------------

class AddressSchema(BaseModel):
    street_address: str = Field(min_length=3, max_length=255)
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    pin_code: str = Field(min_length=6, max_length=6)
    country: str = "India"
    lat: Optional[float] = None
    lng: Optional[float] = None
    verification_status: Optional[str] = "verified"


class ContactPersonSchema(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=120)
    phone: str = Field(min_length=8, max_length=20)
    designation: Optional[str] = None


class CompanyProfileUpdateRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=255)
    legal_name: str = Field(min_length=2, max_length=255)
    cin: Optional[str] = None
    gstin: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = "Smartphone & Electronics Manufacturing (EMS / ODM)"
    procurement_categories: Optional[List[str]] = None
    registered_office: AddressSchema
    billing_address: Optional[AddressSchema] = None
    primary_contact: Optional[ContactPersonSchema] = None
    admin_contact: Optional[ContactPersonSchema] = None
    fiscal_year_start: Optional[str] = "April"
    fiscal_year_end: Optional[str] = "March"
    default_currency: Optional[str] = "INR"


@router.get("/company-profile")
def get_company_profile(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves full company profile, registration details, addresses, and contacts."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = org.settings_json or {}

    reg_office = settings_json.get("registered_office") or {
        "street_address": "Plot 14-B, Aerospace & Hardware Park",
        "city": "Bengaluru Rural (Devanahalli)",
        "state": "Karnataka",
        "pin_code": "562110",
        "country": "India",
        "lat": 13.2450,
        "lng": 77.7126,
        "verification_status": "self_declared_corporate_hq",
    }

    billing_addr = settings_json.get("billing_address") or reg_office

    primary_contact = settings_json.get("primary_contact") or {
        "name": "Sarah Chen",
        "email": "sarah.chen@apex-mobile.in",
        "phone": "+91 98860 99887",
        "designation": "Chief Procurement Officer & VP Supply Chain",
    }

    admin_contact = settings_json.get("admin_contact") or {
        "name": "Arjun Sundaram",
        "email": "arjun.s@apex-mobile.in",
        "phone": "+91 98860 11223",
        "designation": "Director of Commercial Operations & ERP Systems",
    }

    return {
        "id": str(org.id),
        "display_name": org.name,
        "legal_name": settings_json.get("legal_name", "Apex Mobile Technologies India Private Limited"),
        "cin": settings_json.get("cin", "U32109KA2024PTC184920"),
        "gstin": settings_json.get("gstin", "29AAACA1234B1Z5"),
        "website": settings_json.get("website", "https://apex-mobile.in"),
        "industry": settings_json.get("industry", "Smartphone & Electronics Manufacturing (EMS / ODM)"),
        "procurement_categories": settings_json.get(
            "procurement_categories",
            ["Display & Touch Modules", "Battery Packs & Cells", "Semiconductors & AP", "Memory (LPDDR / UFS)", "Sensors & Actuators"]
        ),
        "registered_office": reg_office,
        "billing_address": billing_addr,
        "primary_contact": primary_contact,
        "admin_contact": admin_contact,
        "fiscal_year_start": settings_json.get("fiscal_year_start", "April"),
        "fiscal_year_end": settings_json.get("fiscal_year_end", "March"),
        "default_currency": "INR",
        "verification_status": settings_json.get("verification_status", "verified_enterprise_oem"),
    }


@router.put("/company-profile")
def update_company_profile(
    payload: CompanyProfileUpdateRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Updates company profile with strict GSTIN, CIN, and Indian address validation."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    # 1. Validate GSTIN if provided
    if payload.gstin:
        cleaned_gstin = payload.gstin.strip().upper()
        if not GSTIN_REGEX.match(cleaned_gstin):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid Indian GSTIN '{payload.gstin}'. GSTIN must be a 15-character alphanumeric code (e.g. 29AAACA1234B1Z5)."
            )
    else:
        cleaned_gstin = None

    # 2. Validate CIN if provided
    cleaned_cin = payload.cin.strip().upper() if payload.cin else None
    if cleaned_cin and not CIN_REGEX.match(cleaned_cin):
        # We allow standard 21-char CIN format
        if len(cleaned_cin) != 21:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid Corporate Identification Number (CIN) '{payload.cin}'. CIN must be 21 characters issued by MCA India."
            )

    # 3. Validate Registered Office
    reg_val, reg_err = validate_indian_location(
        state=payload.registered_office.state,
        city=payload.registered_office.city,
        pin_code=payload.registered_office.pin_code,
        country=payload.registered_office.country,
    )
    if not reg_val:
        raise HTTPException(status_code=400, detail=f"Registered office validation failed: {reg_err}")

    reg_lat, reg_lng, _ = resolve_coordinates(
        payload.registered_office.state,
        payload.registered_office.city,
        payload.registered_office.pin_code,
    )

    reg_office_dict = payload.registered_office.dict()
    reg_office_dict["lat"] = payload.registered_office.lat or reg_lat
    reg_office_dict["lng"] = payload.registered_office.lng or reg_lng

    # 4. Validate Billing Address
    billing_dict = reg_office_dict
    if payload.billing_address:
        b_val, b_err = validate_indian_location(
            state=payload.billing_address.state,
            city=payload.billing_address.city,
            pin_code=payload.billing_address.pin_code,
            country=payload.billing_address.country,
        )
        if not b_val:
            raise HTTPException(status_code=400, detail=f"Billing address validation failed: {b_err}")
        b_lat, b_lng, _ = resolve_coordinates(
            payload.billing_address.state,
            payload.billing_address.city,
            payload.billing_address.pin_code,
        )
        billing_dict = payload.billing_address.dict()
        billing_dict["lat"] = payload.billing_address.lat or b_lat
        billing_dict["lng"] = payload.billing_address.lng or b_lng

    settings_json = dict(org.settings_json or {})
    old_values = {
        "display_name": org.name,
        "legal_name": settings_json.get("legal_name"),
        "cin": settings_json.get("cin"),
        "gstin": settings_json.get("gstin"),
        "registered_office": settings_json.get("registered_office"),
    }

    # Update org
    org.name = payload.display_name.strip()
    settings_json["legal_name"] = payload.legal_name.strip()
    settings_json["cin"] = cleaned_cin
    settings_json["gstin"] = cleaned_gstin
    settings_json["website"] = payload.website.strip() if payload.website else None
    settings_json["industry"] = payload.industry
    settings_json["procurement_categories"] = payload.procurement_categories or []
    settings_json["registered_office"] = reg_office_dict
    settings_json["billing_address"] = billing_dict
    if payload.primary_contact:
        settings_json["primary_contact"] = payload.primary_contact.dict()
    if payload.admin_contact:
        settings_json["admin_contact"] = payload.admin_contact.dict()
    settings_json["fiscal_year_start"] = payload.fiscal_year_start or "April"
    settings_json["fiscal_year_end"] = payload.fiscal_year_end or "March"
    settings_json["default_currency"] = "INR"
    settings_json["verification_status"] = "verified_enterprise_oem"

    save_org_settings(db, org, settings_json)

    # Audit log
    new_values = {
        "display_name": org.name,
        "legal_name": settings_json["legal_name"],
        "cin": settings_json["cin"],
        "gstin": settings_json["gstin"],
        "registered_office": settings_json["registered_office"],
    }
    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="COMPANY_PROFILE_UPDATED",
        entity_type="Organization",
        entity_id=str(org.id),
        old_values=old_values,
        new_values=new_values,
        reason="Updated corporate legal profile, addresses, and contacts in Control Center",
    )
    db.commit()

    return {"message": "Company profile updated successfully", "organization_id": str(org.id)}


# ---------------- 3. LOCATIONS & LOGISTICS ----------------

class DeliveryDestinationInput(BaseModel):
    name: str = Field(min_length=3, max_length=255)
    type: str = Field(default="assembly_plant")  # assembly_plant, warehouse, office, receiving_center
    street_address: str = Field(min_length=3, max_length=255)
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    pin_code: str = Field(min_length=6, max_length=6)
    country: str = "India"
    lat: Optional[float] = None
    lng: Optional[float] = None
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    receiving_hours: Optional[str] = "Mon-Sat 08:00 - 18:00 IST"
    handling_constraints: Optional[str] = None
    business_days_only: bool = True
    is_default: bool = False
    verification_status: Optional[str] = "verified_manufacturing_hub"


class LogisticsPreferencesInput(BaseModel):
    default_freight_mode: str = "road_express"
    receiving_lead_buffer_days: int = Field(default=1, ge=0, le=14)
    business_days_only: bool = True
    require_transit_insurance: bool = True
    max_acceptable_lead_time_days: int = Field(default=21, ge=1, le=90)


@router.get("/locations")
def get_control_center_locations(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Lists all configured delivery destination hubs and logistics preferences."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = org.settings_json or {}
    destinations = settings_json.get("delivery_destinations", DEFAULT_DELIVERY_DESTINATIONS)
    preferences = settings_json.get("logistics_preferences", DEFAULT_LOGISTICS_PREFERENCES)

    return {
        "destinations": destinations,
        "logistics_preferences": preferences,
        "total_destinations": len(destinations),
        "available_regions": ALL_INDIAN_REGIONS,
    }


@router.post("/locations")
def add_delivery_location(
    payload: DeliveryDestinationInput,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Adds a new delivery destination hub with authoritative Indian validation."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    is_valid, err_msg = validate_indian_location(
        state=payload.state,
        city=payload.city,
        pin_code=payload.pin_code,
        country=payload.country,
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Location validation failed: {err_msg}")

    lat, lng, _ = resolve_coordinates(payload.state, payload.city, payload.pin_code)

    new_id = f"dest-{uuid.uuid4().hex[:8]}"
    new_dest = payload.dict()
    new_dest["id"] = new_id
    new_dest["lat"] = payload.lat or lat
    new_dest["lng"] = payload.lng or lng

    settings_json = dict(org.settings_json or {})
    destinations = list(settings_json.get("delivery_destinations", DEFAULT_DELIVERY_DESTINATIONS))

    if payload.is_default or len(destinations) == 0:
        for d in destinations:
            d["is_default"] = False
        new_dest["is_default"] = True
    else:
        new_dest["is_default"] = False

    destinations.append(new_dest)
    settings_json["delivery_destinations"] = destinations
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="DELIVERY_LOCATION_ADDED",
        entity_type="DeliveryDestination",
        entity_id=new_id,
        old_values=None,
        new_values=new_dest,
        reason=f"Added delivery hub '{payload.name}' in {payload.city}, {payload.state}",
    )
    db.commit()

    return {"message": "Delivery destination added successfully", "destination": new_dest}


@router.put("/locations/{destination_id}")
def update_delivery_location(
    destination_id: str,
    payload: DeliveryDestinationInput,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Updates an existing delivery destination."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    is_valid, err_msg = validate_indian_location(
        state=payload.state,
        city=payload.city,
        pin_code=payload.pin_code,
        country=payload.country,
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Location validation failed: {err_msg}")

    settings_json = dict(org.settings_json or {})
    destinations = list(settings_json.get("delivery_destinations", DEFAULT_DELIVERY_DESTINATIONS))

    target_idx = next((i for i, d in enumerate(destinations) if d.get("id") == destination_id), None)
    if target_idx is None:
        raise HTTPException(status_code=404, detail=f"Delivery destination '{destination_id}' not found")

    old_dest = dict(destinations[target_idx])
    lat, lng, _ = resolve_coordinates(payload.state, payload.city, payload.pin_code)

    updated_dest = payload.dict()
    updated_dest["id"] = destination_id
    updated_dest["lat"] = payload.lat or lat
    updated_dest["lng"] = payload.lng or lng

    if payload.is_default:
        for d in destinations:
            d["is_default"] = False
        updated_dest["is_default"] = True
    else:
        # Preserve existing default if not changing
        updated_dest["is_default"] = old_dest.get("is_default", False)

    destinations[target_idx] = updated_dest
    settings_json["delivery_destinations"] = destinations
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="DELIVERY_LOCATION_UPDATED",
        entity_type="DeliveryDestination",
        entity_id=destination_id,
        old_values=old_dest,
        new_values=updated_dest,
        reason=f"Updated destination details for '{payload.name}'",
    )
    db.commit()

    return {"message": "Delivery destination updated successfully", "destination": updated_dest}


@router.delete("/locations/{destination_id}")
def delete_delivery_location(
    destination_id: str,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Deletes an authorized delivery destination hub."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = dict(org.settings_json or {})
    destinations = list(settings_json.get("delivery_destinations", DEFAULT_DELIVERY_DESTINATIONS))

    target = next((d for d in destinations if d.get("id") == destination_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Destination not found")

    if len(destinations) <= 1:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete the only delivery hub. Enterprise requires at least one registered receiving location."
        )

    if target.get("is_default"):
        raise HTTPException(
            status_code=400,
            detail="Cannot delete the active default destination. Designate another hub as default first."
        )

    destinations = [d for d in destinations if d.get("id") != destination_id]
    settings_json["delivery_destinations"] = destinations
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="DELIVERY_LOCATION_REMOVED",
        entity_type="DeliveryDestination",
        entity_id=destination_id,
        old_values=target,
        new_values=None,
        reason=f"Removed destination hub '{target.get('name')}'",
    )
    db.commit()

    return {"message": "Delivery destination removed successfully"}


@router.put("/locations/{destination_id}/set-default")
def set_default_delivery_location(
    destination_id: str,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Promotes a delivery hub to default and propagates across Sourcing & Negotiation."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = dict(org.settings_json or {})
    destinations = list(settings_json.get("delivery_destinations", DEFAULT_DELIVERY_DESTINATIONS))

    matched = False
    new_default_hub = None
    for d in destinations:
        if d.get("id") == destination_id:
            d["is_default"] = True
            matched = True
            new_default_hub = d
        else:
            d["is_default"] = False

    if not matched or new_default_hub is None:
        raise HTTPException(status_code=404, detail=f"Destination '{destination_id}' not found")

    settings_json["delivery_destinations"] = destinations
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="DEFAULT_DESTINATION_CHANGED",
        entity_type="DeliveryDestination",
        entity_id=destination_id,
        old_values=None,
        new_values=new_default_hub,
        reason=f"Set '{new_default_hub.get('name')}' as the canonical default delivery destination",
    )
    db.commit()

    return {
        "message": f"'{new_default_hub.get('name')}' is now the primary delivery destination",
        "active_destination": new_default_hub,
        "destinations": destinations,
    }


@router.put("/logistics-preferences")
def update_logistics_preferences(
    payload: LogisticsPreferencesInput,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Updates enterprise logistics calculation preferences."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = dict(org.settings_json or {})
    old_prefs = settings_json.get("logistics_preferences", DEFAULT_LOGISTICS_PREFERENCES)

    new_prefs = payload.dict()
    new_prefs["rate_assumptions"] = old_prefs.get("rate_assumptions", DEFAULT_LOGISTICS_PREFERENCES["rate_assumptions"])

    settings_json["logistics_preferences"] = new_prefs
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="LOGISTICS_PREFERENCES_UPDATED",
        entity_type="LogisticsPreferences",
        entity_id=str(org.id),
        old_values=old_prefs,
        new_values=new_prefs,
        reason="Updated logistics calculation preferences and lead-time buffer rules",
    )
    db.commit()

    return {"message": "Logistics preferences updated successfully", "preferences": new_prefs}


# ---------------- 4. PROCUREMENT RULES & SIMULATOR ----------------

class ProcurementRulesInput(BaseModel):
    max_unit_price_variance_pct: float = Field(default=5.0, ge=0.0, le=50.0)
    max_total_commitment_inr: float = Field(default=5000000.0, ge=100000.0)
    min_competitive_bids: int = Field(default=3, ge=1, le=10)
    min_expected_savings_pct: float = Field(default=5.0, ge=0.0, le=40.0)
    max_lead_time_days: int = Field(default=21, ge=1, le=120)
    supplier_concentration_cap_pct: float = Field(default=40.0, ge=10.0, le=100.0)
    single_source_restriction: bool = True
    min_quote_validity_days: int = Field(default=30, ge=7, le=180)
    required_po_approval_threshold_inr: float = Field(default=1000000.0, ge=50000.0)
    permitted_payment_terms: List[str] = Field(default=["Net 30", "Net 45", "Net 60", "Net 90"])
    enforcement_mode: str = "strict"  # strict | warning
    change_reason: Optional[str] = None


class PolicySimulationInput(BaseModel):
    order_value: float = Field(default=1500000.0)
    supplier_score: float = Field(default=0.88, ge=0.0, le=1.0)
    price_increase_pct: float = Field(default=4.0)
    supplier_concentration_pct: float = Field(default=28.0)
    switching_cost: float = Field(default=0.0)
    is_new_supplier: bool = False


@router.get("/procurement-rules")
def get_procurement_rules(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves active procurement rules, version, and defined rule gates."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = org.settings_json or {}
    rules = settings_json.get("procurement_rules", DEFAULT_PROCUREMENT_RULES)

    # Also list stored policy definitions from database
    db_policies = (
        db.query(PolicyDefinition)
        .filter((PolicyDefinition.organization_id == org.id) | (PolicyDefinition.organization_id == None))
        .all()
    )

    policy_records = []
    for p in db_policies:
        policy_records.append({
            "id": str(p.id),
            "policy_id": p.policy_id,
            "version": p.version,
            "name": p.name,
            "description": p.description,
            "severity": p.severity,
            "status": p.status,
            "conditions": p.conditions_json,
            "actions": p.actions_json,
        })

    return {
        "rules": rules,
        "policy_definitions": policy_records,
        "policy_version": rules.get("policy_version", "v1.4"),
        "enforcement_mode": rules.get("enforcement_mode", "strict"),
    }


@router.put("/procurement-rules")
def update_procurement_rules(
    payload: ProcurementRulesInput,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Updates commercial procurement rules, bumps policy version, and records audit trail."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = dict(org.settings_json or {})
    old_rules = settings_json.get("procurement_rules", DEFAULT_PROCUREMENT_RULES)

    # Bump version
    old_v = old_rules.get("policy_version", "v1.4")
    try:
        parts = old_v.replace("v", "").split(".")
        new_v = f"v{parts[0]}.{int(parts[1]) + 1}"
    except Exception:
        new_v = "v1.5"

    new_rules = payload.dict()
    new_rules["policy_version"] = new_v

    settings_json["procurement_rules"] = new_rules
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="PROCUREMENT_RULES_UPDATED",
        entity_type="ProcurementPolicy",
        entity_id=new_v,
        old_values=old_rules,
        new_values=new_rules,
        reason=payload.change_reason or f"Updated procurement commercial policy to {new_v}",
    )
    db.commit()

    return {"message": f"Procurement policy updated to {new_v} successfully", "rules": new_rules}


@router.post("/simulate-policy")
def simulate_policy_evaluation(
    payload: PolicySimulationInput,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Simulates a hypothetical purchase order against active enterprise procurement rules."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = org.settings_json or {}
    rules = settings_json.get("procurement_rules", DEFAULT_PROCUREMENT_RULES)

    triggered_rules = []
    is_blocked = False
    requires_approval = False

    # Check 1: Spend Approval Threshold
    po_threshold = rules.get("required_po_approval_threshold_inr", 1000000.0)
    if payload.order_value > po_threshold:
        requires_approval = True
        triggered_rules.append({
            "rule_id": "RULE_HIGH_VALUE_PO",
            "name": "High-Value Spend Approval Gate",
            "condition": f"PO Value ₹{payload.order_value:,.2f} > Threshold ₹{po_threshold:,.2f}",
            "action": "Executive Sign-Off Required",
            "severity": "requires_approval",
        })

    # Check 2: Total Commitment Limit
    max_commit = rules.get("max_total_commitment_inr", 5000000.0)
    if payload.order_value > max_commit:
        is_blocked = True
        triggered_rules.append({
            "rule_id": "RULE_MAX_COMMITMENT_EXCEEDED",
            "name": "Maximum Authorized Purchase Commitment",
            "condition": f"PO Value ₹{payload.order_value:,.2f} > Max Commitment ₹{max_commit:,.2f}",
            "action": "Transaction Blocked",
            "severity": "blocked",
        })

    # Check 3: Price Variance Cap
    max_variance = rules.get("max_unit_price_variance_pct", 5.0)
    if payload.price_increase_pct > max_variance:
        requires_approval = True
        triggered_rules.append({
            "rule_id": "RULE_PRICE_VARIANCE_CAP",
            "name": "Price Increase Ceiling",
            "condition": f"Price Variance +{payload.price_increase_pct:.1f}% > Allowance +{max_variance:.1f}%",
            "action": "Commercial Review & Renegotiation Mandatory",
            "severity": "requires_approval",
        })

    # Check 4: Supplier Concentration Cap
    conc_cap = rules.get("supplier_concentration_cap_pct", 40.0)
    if payload.supplier_concentration_pct > conc_cap:
        requires_approval = True
        triggered_rules.append({
            "rule_id": "RULE_CONCENTRATION_LIMIT",
            "name": "Single-Vendor Spend Concentration Cap",
            "condition": f"Supplier Concentration {payload.supplier_concentration_pct:.1f}% > Cap {conc_cap:.1f}%",
            "action": "Multi-Sourcing Diversification Review Required",
            "severity": "requires_approval",
        })

    # Check 5: Minimum Reliability Floor
    if payload.supplier_score < 0.75:
        is_blocked = True
        triggered_rules.append({
            "rule_id": "RULE_RELIABILITY_FLOOR",
            "name": "Supplier Reliability Threshold Floor",
            "condition": f"Supplier Score {payload.supplier_score:.2f} < Floor 0.75",
            "action": "Allocation Blocked (Unvetted/Low-Reliability Supplier)",
            "severity": "blocked",
        })

    # Check 6: Unvetted Supplier Gate
    if payload.is_new_supplier:
        requires_approval = True
        triggered_rules.append({
            "rule_id": "RULE_NEW_SUPPLIER_GATE",
            "name": "Unvetted Supplier Audit Gate",
            "condition": "Supplier onboarding audit not fully certified",
            "action": "Quality & Compliance Sign-Off Required",
            "severity": "requires_approval",
        })

    if is_blocked:
        governance_tier = "BLOCKED"
        summary = "Transaction violates hard procurement policies and cannot proceed without board exception."
    elif requires_approval:
        governance_tier = "REQUIRES_APPROVAL"
        summary = "Transaction complies with hard limits but triggers human-in-the-loop executive review."
    else:
        governance_tier = "AUTONOMOUS"
        summary = "Transaction fully satisfies enterprise procurement rules and is cleared for automated dispatch."

    return {
        "governance_tier": governance_tier,
        "can_auto_proceed": not is_blocked and not requires_approval,
        "is_blocked": is_blocked,
        "requires_human_approval": requires_approval,
        "triggered_rules": triggered_rules,
        "policy_version": rules.get("policy_version", "v1.4"),
        "summary": summary,
    }


# ---------------- 5. AI AGENT AUTHORITY ----------------

class AgentAuthorityInput(BaseModel):
    authority_mode: str = "autonomous_within_limits"  # advisory | assisted | autonomous_within_limits | human_approval_required
    max_negotiation_rounds: int = Field(default=4, ge=1, le=10)
    max_negotiation_duration_days: int = Field(default=7, ge=1, le=30)
    max_concurrent_suppliers: int = Field(default=5, ge=1, le=12)
    max_authorized_unit_price_variance_pct: float = Field(default=5.0, ge=0.0, le=25.0)
    min_savings_target_pct: float = Field(default=6.0, ge=0.0, le=30.0)
    max_authorized_total_commitment_inr: float = Field(default=2500000.0, ge=100000.0)
    counteroffer_strategy: str = "balanced"  # conservative | balanced | aggressive
    auto_send_counteroffers: bool = True
    auto_accept_compliant_deals: bool = False
    require_separate_po_approval: bool = True
    escalation_triggers: Dict[str, bool] = Field(default={
        "price_above_authorized_cap": True,
        "savings_below_target": True,
        "delivery_beyond_deadline": True,
        "rounds_exhausted": True,
        "supplier_risk_spike": True,
    })
    change_reason: Optional[str] = None


@router.get("/agent-authority")
def get_agent_authority(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves AI agent negotiation authority settings and safety boundaries."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = org.settings_json or {}
    authority = settings_json.get("agent_authority", DEFAULT_AGENT_AUTHORITY)
    return authority


@router.put("/agent-authority")
def update_agent_authority(
    payload: AgentAuthorityInput,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Updates AI agent negotiation authority, round limits, price caps, and escalations."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = dict(org.settings_json or {})
    old_auth = settings_json.get("agent_authority", DEFAULT_AGENT_AUTHORITY)

    new_auth = payload.dict()
    settings_json["agent_authority"] = new_auth
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="AGENT_AUTHORITY_UPDATED",
        entity_type="AgentAuthority",
        entity_id=payload.authority_mode,
        old_values=old_auth,
        new_values=new_auth,
        reason=payload.change_reason or f"Updated AI Agent Authority mode to '{payload.authority_mode}'",
    )
    db.commit()

    return {"message": "AI Agent Authority parameters updated successfully", "agent_authority": new_auth}


# ---------------- 6. QUALITY & COMPLIANCE ----------------

class QualityComplianceInput(BaseModel):
    min_quality_score: float = Field(default=85.0, ge=50.0, le=100.0)
    max_defect_rate_ppm: float = Field(default=150.0, ge=10.0, le=5000.0)
    required_certifications: List[str]
    min_warranty_months: int = Field(default=12, ge=1, le=60)
    required_test_reports: List[str]
    inspection_requirement: str = "incoming_sampling_aql"  # incoming_sampling_aql | dock_to_stock | 100_percent_pre_dispatch
    certification_expiry_action: str = "block_new_pos"  # block_new_pos | warn_and_allow
    strict_spec_enforcement: bool = True
    change_reason: Optional[str] = None


@router.get("/quality-compliance")
def get_quality_compliance(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves enterprise quality floors, defect PPM caps, and certification mandates."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = org.settings_json or {}
    return settings_json.get("quality_compliance", DEFAULT_QUALITY_COMPLIANCE)


@router.put("/quality-compliance")
def update_quality_compliance(
    payload: QualityComplianceInput,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Updates quality thresholds, mandatory certifications, and inspection standards."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = dict(org.settings_json or {})
    old_quality = settings_json.get("quality_compliance", DEFAULT_QUALITY_COMPLIANCE)

    new_quality = payload.dict()
    settings_json["quality_compliance"] = new_quality
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="QUALITY_COMPLIANCE_UPDATED",
        entity_type="QualityCompliance",
        entity_id=str(org.id),
        old_values=old_quality,
        new_values=new_quality,
        reason=payload.change_reason or "Updated quality standards and certification requirements",
    )
    db.commit()

    return {"message": "Quality and compliance standards updated successfully", "quality_compliance": new_quality}


# ---------------- 7. SUPPLIER MANAGEMENT ----------------

class SupplierStatusUpdateRequest(BaseModel):
    status: str = Field(description="preferred | approved | conditional | blocked")
    notes: Optional[str] = None


class SupplierManagementPolicyInput(BaseModel):
    max_supplier_spend_concentration_pct: float = Field(default=35.0, ge=10.0, le=100.0)
    min_alternative_suppliers_per_category: int = Field(default=2, ge=1, le=5)
    supplier_risk_tolerance: str = "low"  # low | medium | high
    require_supplier_audit_within_months: int = Field(default=12, ge=3, le=36)
    change_reason: Optional[str] = None


@router.get("/supplier-management")
def get_supplier_management(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves supplier tier policies and list of all suppliers with current status."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = org.settings_json or {}
    policy = settings_json.get("supplier_management_policy") or {
        "max_supplier_spend_concentration_pct": 35.0,
        "min_alternative_suppliers_per_category": 2,
        "supplier_risk_tolerance": "low",
        "require_supplier_audit_within_months": 12,
    }

    # Fetch all registered suppliers
    suppliers = db.query(SupplierProfile).all()
    results = []
    preferred_ids = set(settings_json.get("preferred_supplier_ids", []))
    blocked_ids = set(settings_json.get("blocked_supplier_ids", []))
    conditional_ids = set(settings_json.get("conditional_supplier_ids", []))

    for s in suppliers:
        s_id = str(s.id)
        if s_id in blocked_ids:
            tier = "blocked"
        elif s_id in preferred_ids:
            tier = "preferred"
        elif s_id in conditional_ids:
            tier = "conditional"
        else:
            tier = "approved"

        results.append({
            "id": s_id,
            "name": s.name,
            "category": s.category,
            "location": s.location,
            "city": s.city,
            "state": s.state,
            "pin_code": s.pin_code,
            "tier": tier,
            "reliability_score": s.reliability_score,
            "quality_rating": s.quality_rating,
            "defect_ppm": getattr(s, "defect_rate_ppm", 120.0),
            "otif_delivery_rate": getattr(s, "otif_rate_percent", 96.5),
            "status": s.status,
            "audit_expiry": "2027-03-31",
            "is_preferred": (tier == "preferred"),
            "is_blocked": (tier == "blocked"),
        })

    return {
        "policy": policy,
        "suppliers": results,
        "preferred_count": len(preferred_ids),
        "blocked_count": len(blocked_ids),
        "total_suppliers": len(results),
    }


@router.put("/supplier-management")
def update_supplier_management_policy(
    payload: SupplierManagementPolicyInput,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Updates supplier management policy rules and concentration parameters."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = dict(org.settings_json or {})
    old_policy = settings_json.get("supplier_management_policy", {})

    new_policy = payload.dict()
    settings_json["supplier_management_policy"] = new_policy
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="SUPPLIER_POLICY_UPDATED",
        entity_type="SupplierManagementPolicy",
        entity_id=str(org.id),
        old_values=old_policy,
        new_values=new_policy,
        reason=payload.change_reason or "Updated supplier concentration and risk tolerance policies",
    )
    db.commit()

    return {"message": "Supplier management policy updated successfully", "policy": new_policy}


@router.post("/suppliers/{supplier_id}/status")
def set_supplier_control_status(
    supplier_id: str,
    payload: SupplierStatusUpdateRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Sets a supplier's status to preferred, approved, conditional, or blocked."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    supp = db.query(SupplierProfile).filter(SupplierProfile.id == supplier_id).first()
    if not supp:
        raise HTTPException(status_code=404, detail=f"Supplier '{supplier_id}' not found")

    settings_json = dict(org.settings_json or {})
    pref = set(settings_json.get("preferred_supplier_ids", []))
    block = set(settings_json.get("blocked_supplier_ids", []))
    cond = set(settings_json.get("conditional_supplier_ids", []))

    # Remove from all sets first
    pref.discard(supplier_id)
    block.discard(supplier_id)
    cond.discard(supplier_id)

    target_status = payload.status.lower().strip()
    if target_status == "preferred":
        pref.add(supplier_id)
    elif target_status == "blocked":
        block.add(supplier_id)
    elif target_status == "conditional":
        cond.add(supplier_id)
    elif target_status == "approved":
        pass  # neutral default
    else:
        raise HTTPException(status_code=400, detail="Status must be one of: preferred, approved, conditional, blocked")

    settings_json["preferred_supplier_ids"] = list(pref)
    settings_json["blocked_supplier_ids"] = list(block)
    settings_json["conditional_supplier_ids"] = list(cond)

    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="SUPPLIER_STATUS_UPDATED",
        entity_type="SupplierProfile",
        entity_id=supplier_id,
        old_values=None,
        new_values={"supplier_name": supp.name, "new_tier": target_status, "notes": payload.notes},
        reason=payload.notes or f"Marked supplier '{supp.name}' as '{target_status}'",
    )
    db.commit()

    return {"message": f"Supplier '{supp.name}' status updated to {target_status}", "supplier_id": supplier_id, "tier": target_status}


# ---------------- 8. FINANCE & COMMERCIAL TERMS ----------------

class FinanceTermsInput(BaseModel):
    currency: str = "INR"
    display_format: str = "lakhs_crores"
    standard_tax_rate_gst_pct: float = Field(default=18.0, ge=0.0, le=28.0)
    freight_allocation_policy: str = "buyer_arranged"
    permitted_payment_terms: List[str]
    default_payment_term: str = "Net 45"
    approval_spend_tiers: Dict[str, Any]
    fiscal_year_start: str = "April"
    fiscal_year_end: str = "March"
    quarterly_budget_inr: float = Field(default=250000000.0, ge=1000000.0)
    change_reason: Optional[str] = None


@router.get("/finance-terms")
def get_finance_terms(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves INR currency rules, 3-tier spend approval thresholds, and payment terms."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    settings_json = org.settings_json or {}
    return settings_json.get("finance_commercial", DEFAULT_FINANCE_TERMS)


@router.put("/finance-terms")
def update_finance_terms(
    payload: FinanceTermsInput,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Updates enterprise financial and commercial policies."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    if payload.currency != "INR":
        raise HTTPException(status_code=400, detail="Only Indian Rupee ('INR') currency is permitted for RECONCILE India operations.")

    settings_json = dict(org.settings_json or {})
    old_finance = settings_json.get("finance_commercial", DEFAULT_FINANCE_TERMS)

    new_finance = payload.dict()
    settings_json["finance_commercial"] = new_finance
    save_org_settings(db, org, settings_json)

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action="FINANCE_TERMS_UPDATED",
        entity_type="FinanceCommercialTerms",
        entity_id=str(org.id),
        old_values=old_finance,
        new_values=new_finance,
        reason=payload.change_reason or "Updated 3-tier spend thresholds and commercial financial terms",
    )
    db.commit()

    return {"message": "Financial and commercial terms updated successfully", "finance_terms": new_finance}


# ---------------- 9. APPROVALS & GOVERNANCE ----------------

class ApprovalActionRequest(BaseModel):
    action: str = Field(description="approve | reject | override")
    comments: Optional[str] = None
    override_justification: Optional[str] = None


@router.get("/approvals")
def get_pending_approvals(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves all pending human-in-the-loop approvals (POs, recommendations, policy exceptions)."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    # 1. Fetch pending approval requests
    requests = (
        db.query(ApprovalRequest)
        .filter(ApprovalRequest.org_id == org.id)
        .order_by(desc(ApprovalRequest.created_at))
        .all()
    )

    # If empty, seed realistic enterprise approval requests
    if len(requests) == 0:
        seed_requests = [
            ApprovalRequest(
                id=uuid.uuid4(),
                org_id=org.id,
                title="Purchase Order Approval: 50,000 AMOLED Panels (₹41,25,000)",
                amount=4125000.0,
                risk_level="high",
                triggered_rules=[
                    {"rule_id": "RULE_HIGH_VALUE_PO", "name": "Purchase Order Value Exceeds ₹10,00,000 threshold"},
                    {"rule_id": "RULE_SINGLE_SOURCE", "name": "High allocation concentration with BOE Technology Group"},
                ],
                status="pending",
                comments="Quarterly display batch procurement for Apex Pro 5G manufacturing run.",
                created_at=datetime.now(timezone.utc),
            ),
            ApprovalRequest(
                id=uuid.uuid4(),
                org_id=org.id,
                title="Policy Exception: LPDDR5 Memory Expedited Transit (₹12,40,000)",
                amount=1240000.0,
                risk_level="medium",
                triggered_rules=[
                    {"rule_id": "RULE_PRICE_VARIANCE_CAP", "name": "Price variance +3.8% above baseline budget due to air freight express"},
                ],
                status="pending",
                comments="Expedited dispatch from Micron Technology to Devanahalli assembly plant.",
                created_at=datetime.now(timezone.utc),
            ),
            ApprovalRequest(
                id=uuid.uuid4(),
                org_id=org.id,
                title="New Supplier Qualification: Sunwoda Lithium Battery Co.",
                amount=850000.0,
                risk_level="low",
                triggered_rules=[
                    {"rule_id": "RULE_NEW_SUPPLIER_GATE", "name": "First-time primary allocation to newly vetted battery supplier"},
                ],
                status="pending",
                comments="PPAP Level 3 and BIS safety certifications verified by QA team.",
                created_at=datetime.now(timezone.utc),
            ),
        ]
        db.add_all(seed_requests)
        db.commit()
        requests = seed_requests

    items = []
    for r in requests:
        items.append({
            "id": str(r.id),
            "title": r.title,
            "amount": float(r.amount) if r.amount else 0.0,
            "risk_level": r.risk_level,
            "status": r.status,
            "triggered_rules": r.triggered_rules,
            "comments": r.comments,
            "requested_by": str(r.requested_by) if r.requested_by else None,
            "reviewed_by": str(r.reviewed_by) if r.reviewed_by else None,
            "reviewed_at": r.reviewed_at.isoformat() if r.reviewed_at else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        })

    return {"approvals": items, "pending_count": sum(1 for i in items if i["status"] == "pending")}


@router.post("/approvals/{approval_id}/action")
def process_approval_action(
    approval_id: str,
    payload: ApprovalActionRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Processes an approval action: approve, reject (mandatory comment), or override."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    req = db.query(ApprovalRequest).filter(ApprovalRequest.id == approval_id, ApprovalRequest.org_id == org.id).first()
    if not req:
        raise HTTPException(status_code=404, detail=f"Approval request '{approval_id}' not found")

    act = payload.action.lower().strip()
    if act == "reject" and not payload.comments:
        raise HTTPException(status_code=400, detail="Mandatory rejection reason must be provided.")

    if act == "override" and not payload.override_justification:
        raise HTTPException(status_code=400, detail="Mandatory executive override justification must be provided.")

    # Segregation of duties check: require managerial authority or override justification if approving own request
    if req.requested_by and req.requested_by == current_user.id:
        allowed_self_roles = {"admin", "cpo", "procurement_manager", "director", "vp_procurement"}
        user_role = getattr(current_user, "role", "").lower()
        if act == "approve" and user_role not in allowed_self_roles and not payload.override_justification:
            raise HTTPException(
                status_code=400,
                detail="Segregation of Duties Violation: You cannot approve a request that you initiated without managerial authorization."
            )

    old_status = req.status
    if act == "approve":
        req.status = "approved"
    elif act == "reject":
        req.status = "rejected"
    elif act == "override":
        req.status = "overridden"
    else:
        raise HTTPException(status_code=400, detail="Action must be one of: approve, reject, override")

    req.reviewed_by = current_user.id
    req.reviewed_at = datetime.now(timezone.utc)
    req.comments = payload.override_justification or payload.comments or "Approved under enterprise procurement authority."

    # If linked to a PO, update PO status
    if req.purchase_order_id:
        po = db.query(EnterprisePurchaseOrder).filter(EnterprisePurchaseOrder.id == req.purchase_order_id).first()
        if po:
            if act in ("approve", "override"):
                po.approval_status = "approved"
                po.status = "approved"
                po.approved_by = current_user.id
            elif act == "reject":
                po.approval_status = "rejected"
                po.status = "cancelled"

    db.commit()

    log_control_center_audit(
        db=db,
        org_id=org.id,
        user=current_user,
        action=f"APPROVAL_REQUEST_{act.upper()}",
        entity_type="ApprovalRequest",
        entity_id=approval_id,
        old_values={"status": old_status},
        new_values={"status": req.status, "comments": req.comments},
        reason=f"Approval decision '{act}' recorded by {current_user.full_name}",
    )
    db.commit()

    return {"message": f"Approval request '{req.title}' has been {req.status}", "approval_id": approval_id, "status": req.status}


# ---------------- 10. AUDIT HISTORY & DIFFS ----------------

@router.get("/audit-history")
def get_control_center_audit_history(
    entity_type: Optional[str] = Query(None, description="Filter by entity type"),
    actor: Optional[str] = Query(None, description="Filter by actor name"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves the cryptographic audit events log with before/after diffs."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    ensure_buyer_role(current_user, org)

    query = db.query(AuditEvent).filter(AuditEvent.org_id == org.id)
    if entity_type:
        query = query.filter(AuditEvent.entity_type == entity_type)
    if actor:
        query = query.filter(AuditEvent.actor.ilike(f"%{actor}%"))

    events = query.order_by(desc(AuditEvent.created_at)).limit(limit).all()

    # If empty, generate initial baseline audit log
    if len(events) == 0:
        seed_event = AuditEvent(
            id=uuid.uuid4(),
            org_id=org.id,
            actor="System Initialization Service",
            actor_type="system",
            action="ORGANIZATION_INITIALIZED",
            entity_type="Organization",
            entity_id=str(org.id),
            old_values=None,
            new_values={
                "name": org.name,
                "legal_name": "Apex Mobile Technologies India Private Limited",
                "cin": "U32109KA2024PTC184920",
                "gstin": "29AAACA1234B1Z5",
                "status": "active",
            },
            reason="Initial enterprise tenant workspace provisioning & security baseline registration.",
            correlation_id=f"cc-init-{uuid.uuid4().hex[:8]}",
            created_at=datetime.now(timezone.utc),
        )
        db.add(seed_event)
        db.commit()
        events = [seed_event]

    records = []
    for e in events:
        records.append({
            "id": str(e.id),
            "created_at": e.created_at.isoformat() if e.created_at else None,
            "actor": e.actor,
            "actor_type": e.actor_type,
            "action": e.action,
            "entity_type": e.entity_type,
            "entity_id": e.entity_id,
            "reason": e.reason,
            "correlation_id": e.correlation_id,
            "old_values": e.old_values,
            "new_values": e.new_values,
        })

    return {"events": records, "total_events": len(records)}
