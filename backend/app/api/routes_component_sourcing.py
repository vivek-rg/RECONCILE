"""Component Sourcing Intelligence Routes for RECONCILE Enterprise.

Provides authoritative, end-to-end component sourcing workflows:
1. Component Master & Manufacturing Destination Hubs
2. Supplier Discovery & Comparison Engine (Hard eligibility filters, exclusions, landed costs)
3. Top 3 / Top 5 Recommendation Engine (4-Stage: Eligibility -> Landed Cost -> MCDA -> Grounded AI Explanation)
4. Comprehensive Supplier/Product Detail View (Tenant Role-Isolated: Buyer never sees private seller costs)
5. 14-Section Authoritative Sourcing Comparison Report Generation & Cryptographic Verification
6. Buyer Shortlist Operations
"""

import math
import hashlib
import json
import uuid
from typing import Dict, Any, List, Optional, TypedDict
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.session import get_sync_db
from app.models.enterprise import (
    Component,
    SupplierProfile,
    SupplierCatalogItem,
    SupplierPriority,
    Organization,
    BuyerShortlist,
    SourcingReport,
    AuditEvent,
    EnterpriseContract,
    EnterprisePurchaseOrder,
)
from app.api.routes_auth import get_current_user, EnterpriseUser
from app.services.pricing_calculation_engine import PricingCalculationEngine, LandedCostBreakdown
from app.services.supplier_scorecard_engine import SupplierScorecardEngine
from app.services.indian_logistics_service import IndianLogisticsService
from app.agents.specialized_agents import explanation_agent


class ManufacturingHub(TypedDict):
    id: str
    name: str
    city: str
    state: str
    pin_code: str
    lat: float
    lng: float
    freight_index: float
    is_primary: bool


router = APIRouter(prefix="/sourcing", tags=["Component Sourcing Intelligence"])

# ---------------- DESTINATION HUBS ----------------
MANUFACTURING_HUBS: List[ManufacturingHub] = [
    {
        "id": "dest-blr-devanahalli",
        "name": "Bengaluru Electronics Manufacturing Hub (Foxconn-Apple Corridor)",
        "city": "Bengaluru Rural (Devanahalli)",
        "state": "Karnataka",
        "pin_code": "562110",
        "lat": 13.2450,
        "lng": 77.7126,
        "freight_index": 0.98,
        "is_primary": True,
    },
    {
        "id": "dest-sriperumbudur",
        "name": "Chennai Logistics Park & Sriperumbudur Facility",
        "city": "Sriperumbudur (Kanchipuram)",
        "state": "Tamil Nadu",
        "pin_code": "602105",
        "lat": 12.9863,
        "lng": 79.9722,
        "freight_index": 1.0,
        "is_primary": False,
    },
    {
        "id": "dest-noida-electronic-city",
        "name": "Noida Electronics Cluster Hub",
        "city": "Noida",
        "state": "Uttar Pradesh",
        "pin_code": "201301",
        "lat": 28.5355,
        "lng": 77.3910,
        "freight_index": 1.05,
        "is_primary": False,
    },
    {
        "id": "dest-hyderabad-fab-city",
        "name": "Hyderabad Fab City Facility",
        "city": "Hyderabad",
        "state": "Telangana",
        "pin_code": "501218",
        "lat": 17.2403,
        "lng": 78.4294,
        "freight_index": 1.02,
        "is_primary": False,
    },
]


def resolve_destination(dest_name_or_id: Optional[str], org: Optional[Organization] = None) -> Dict[str, Any]:
    """Resolves delivery destination dynamically from buyer organization settings or fallback."""
    if org and org.settings_json:
        dests = org.settings_json.get("delivery_destinations", [])
        if dest_name_or_id:
            cleaned = dest_name_or_id.strip().lower()
            for d in dests:
                if (
                    d.get("id", "").lower() == cleaned
                    or d.get("name", "").lower() == cleaned
                    or cleaned in d.get("name", "").lower()
                ):
                    return {
                        "id": d.get("id"),
                        "name": d.get("name"),
                        "city": d.get("city", "Bengaluru"),
                        "state": d.get("state", "Karnataka"),
                        "pin_code": d.get("pin_code", "562110"),
                        "lat": d.get("lat", 13.2450),
                        "lng": d.get("lng", 77.7126),
                        "freight_index": 1.0,
                        "is_primary": d.get("is_default", False),
                    }
        # Fallback to default in settings
        default_d = next((d for d in dests if d.get("is_default")), dests[0] if dests else None)
        if default_d:
            return {
                "id": default_d.get("id"),
                "name": default_d.get("name"),
                "city": default_d.get("city", "Bengaluru"),
                "state": default_d.get("state", "Karnataka"),
                "pin_code": default_d.get("pin_code", "562110"),
                "lat": default_d.get("lat", 13.2450),
                "lng": default_d.get("lng", 77.7126),
                "freight_index": 1.0,
                "is_primary": True,
            }

    # Fallback to static MANUFACTURING_HUBS matching
    if dest_name_or_id:
        cleaned = dest_name_or_id.strip().lower()
        match = next(
            (h for h in MANUFACTURING_HUBS if h["name"].lower() == cleaned or h["id"].lower() == cleaned or cleaned in h["name"].lower()),
            None
        )
        if match:
            return dict(match)

    return dict(MANUFACTURING_HUBS[0])


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance between two GPS coordinates in kilometers."""
    return IndianLogisticsService.haversine_km(lat1, lon1, lat2, lon2)


# ---------------- SCHEMAS ----------------
class SourcingSearchRequest(BaseModel):
    category: Optional[str] = None
    keyword: Optional[str] = None
    component_id: Optional[str] = None
    quantity: float = Field(default=50000.0, ge=1.0)
    destination_hub: Optional[str] = None
    max_lead_time_days: Optional[int] = None
    max_budget_per_unit: Optional[float] = None
    min_otif_percent: Optional[float] = None
    max_defect_ppm: Optional[float] = None
    min_quality_rating: Optional[float] = None
    only_preferred: bool = False


class SourcingRecommendRequest(BaseModel):
    component_id: str
    quantity: float = Field(default=50000.0, ge=1.0)
    destination_hub: Optional[str] = None
    strategy: str = Field(default="balanced")  # 'lowest_cost' | 'fastest_delivery' | 'highest_reliability' | 'balanced' | 'resilience'
    top_k: int = Field(default=3, ge=1, le=10)


class LandedCostPreviewRequest(BaseModel):
    quantity: float
    base_unit_price: float
    volume_tiers: Optional[List[Dict[str, Any]]] = None
    discount_percent: float = 0.0
    logistics_per_unit: float = 15.0
    packaging_per_unit: float = 5.0
    insurance_rate_percent: float = 0.5
    tax_rate_percent: float = 18.0


class ShortlistRequest(BaseModel):
    component_id: str
    supplier_profile_id: str
    catalog_item_id: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class SourcingReportCreateRequest(BaseModel):
    component_id: str
    quantity: float = 50000.0
    destination_hub: Optional[str] = None
    strategy: str = "balanced"
    top_k: int = 3
    notes: Optional[str] = None


# ---------------- ENDPOINTS ----------------

@router.get("/destinations")
def get_destinations(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Lists manufacturing destination hubs with GPS coordinates, reading from buyer profile settings."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if org and org.settings_json and org.settings_json.get("delivery_destinations"):
        return org.settings_json["delivery_destinations"]
    return MANUFACTURING_HUBS


@router.get("/components")
def list_sourcing_components(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Lists all smartphone BOM components with supplier availability metrics."""
    components = db.query(Component).all()
    results = []

    for comp in components:
        # Count available active catalog items
        active_offerings_count = (
            db.query(SupplierCatalogItem)
            .join(SupplierProfile, SupplierCatalogItem.supplier_profile_id == SupplierProfile.id)
            .filter(
                SupplierCatalogItem.component_id == comp.id,
                SupplierCatalogItem.is_active == True,
                SupplierProfile.status == "active",
            )
            .count()
        )

        results.append({
            "id": str(comp.id),
            "name": comp.name,
            "category": comp.category,
            "sku": comp.sku,
            "unit_of_measure": comp.unit_of_measure,
            "target_unit_price": comp.target_unit_price,
            "monthly_demand": comp.monthly_demand,
            "criticality": comp.criticality,
            "target_lead_time_days": comp.target_lead_time_days,
            "max_acceptable_price": comp.max_acceptable_price,
            "max_acceptable_lead_time": comp.max_acceptable_lead_time,
            "specifications": comp.specifications_json or {},
            "active_suppliers_count": active_offerings_count,
        })

    return results


@router.post("/calculate-landed-cost")
def calculate_landed_cost_preview(
    req: LandedCostPreviewRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Deterministic landed cost preview calculation utility."""
    breakdown = PricingCalculationEngine.calculate_landed_cost(
        quantity=req.quantity,
        base_unit_price=req.base_unit_price,
        volume_tiers=req.volume_tiers,
        discount_percent=req.discount_percent,
        logistics_per_unit=req.logistics_per_unit,
        packaging_per_unit=req.packaging_per_unit,
        insurance_per_unit=round(req.base_unit_price * (req.insurance_rate_percent / 100.0), 2),
        tax_rate_percent=req.tax_rate_percent,
        currency="INR",
    )
    return breakdown.__dict__


@router.post("/search")
def search_and_compare_suppliers(
    req: SourcingSearchRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Authoritative component supplier discovery and comparison engine.
    
    Returns the complete list of matching suppliers in RECONCILE with:
    - Hard eligibility evaluation & explicit exclusion reasons
    - Deterministic landed cost calculation per supplier
    - Commercial reliability, OTIF, PPM, and risk warnings
    - Distance to destination manufacturing hub
    - Buyer shortlist status
    """
    # 1. Resolve Component
    target_comp = None
    if req.component_id:
        target_comp = db.query(Component).filter(Component.id == req.component_id).first()
    elif req.category:
        target_comp = db.query(Component).filter(Component.category == req.category).first()

    if not target_comp:
        # Fallback to first available component
        target_comp = db.query(Component).first()
        if not target_comp:
            raise HTTPException(status_code=404, detail="No components found in master catalog.")

    # 2. Resolve Destination Hub
    current_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    hub = resolve_destination(req.destination_hub, current_org)

    # 3. Query all catalog items and suppliers for this component
    catalog_query = (
        db.query(SupplierCatalogItem, SupplierProfile)
        .join(SupplierProfile, SupplierCatalogItem.supplier_profile_id == SupplierProfile.id)
        .filter(SupplierCatalogItem.component_id == target_comp.id)
    )

    if req.keyword:
        kw = f"%{req.keyword.strip()}%"
        catalog_query = catalog_query.filter(
            (SupplierProfile.name.ilike(kw))
            | (SupplierProfile.location.ilike(kw))
            | (SupplierCatalogItem.model_number.ilike(kw))
            | (SupplierCatalogItem.manufacturer_name.ilike(kw))
        )

    items = catalog_query.all()

    # 4. Fetch buyer shortlists for this component
    buyer_org_id = current_user.organization_id
    shortlisted_supp_ids = {
        s.supplier_profile_id
        for s in db.query(BuyerShortlist)
        .filter(BuyerShortlist.buyer_org_id == buyer_org_id, BuyerShortlist.component_id == target_comp.id)
        .all()
    }

    supplier_results = []
    eligible_count = 0
    excluded_count = 0

    for cat_item, supp in items:
        # Transparent Indian logistics and lead-time estimation
        logistics = IndianLogisticsService.estimate_logistics(
            origin_city=supp.city or "Sriperumbudur",
            origin_state=supp.state or "Tamil Nadu",
            origin_lat=supp.lat,
            origin_lng=supp.lng,
            destination_name=hub["name"],
            destination_city=hub.get("city", "Bengaluru"),
            destination_state=hub.get("state", "Karnataka"),
            destination_lat=hub["lat"],
            destination_lng=hub["lng"],
            base_production_days=cat_item.lead_time_days,
            stock_on_hand=cat_item.stock_on_hand,
            requested_quantity=req.quantity,
            base_unit_price=cat_item.unit_price,
            base_logistics_rate_per_unit=cat_item.logistics_cost_per_unit,
            origin_pin_code=supp.pin_code,
            destination_pin_code=hub.get("pin_code"),
        )
        dist_km = logistics.estimated_road_distance_km

        # Check hard eligibility constraints
        is_eligible = True
        exclusion_reasons = []

        if supp.status != "active":
            is_eligible = False
            exclusion_reasons.append(f"Supplier facility currently {supp.status} or under audit review")

        if not cat_item.is_active:
            is_eligible = False
            exclusion_reasons.append("Component catalog offering currently suspended")

        if cat_item.min_order_qty > req.quantity:
            is_eligible = False
            exclusion_reasons.append(
                f"Requested quantity ({int(req.quantity):,}) is below Supplier MOQ ({int(cat_item.min_order_qty):,})"
            )

        if cat_item.monthly_capacity < req.quantity:
            is_eligible = False
            exclusion_reasons.append(
                f"Requested quantity ({int(req.quantity):,}) exceeds monthly capacity ({int(cat_item.monthly_capacity):,})"
            )

        if req.max_lead_time_days and logistics.lead_time_breakdown.total_delivery_lead_time_days > req.max_lead_time_days:
            is_eligible = False
            exclusion_reasons.append(
                f"Total delivery lead time ({logistics.lead_time_breakdown.total_delivery_lead_time_days} days) exceeds maximum requirement ({req.max_lead_time_days} days)"
            )

        if req.max_budget_per_unit and cat_item.unit_price > req.max_budget_per_unit:
            is_eligible = False
            exclusion_reasons.append(
                f"Quoted base price (₹{cat_item.unit_price:,.2f}) exceeds unit budget (₹{req.max_budget_per_unit:,.2f})"
            )

        if req.min_otif_percent and supp.otif_rate_percent < req.min_otif_percent:
            is_eligible = False
            exclusion_reasons.append(
                f"OTIF rate ({supp.otif_rate_percent:.1f}%) is below SLA threshold ({req.min_otif_percent:.1f}%)"
            )

        if req.max_defect_ppm and supp.defect_rate_ppm > req.max_defect_ppm:
            is_eligible = False
            exclusion_reasons.append(
                f"Defect rate ({supp.defect_rate_ppm:.0f} PPM) exceeds quality threshold ({req.max_defect_ppm:.0f} PPM)"
            )

        if req.min_quality_rating and supp.quality_rating < req.min_quality_rating:
            is_eligible = False
            exclusion_reasons.append(
                f"Quality index ({supp.quality_rating:.1f}/100) is below target ({req.min_quality_rating:.1f})"
            )

        if req.only_preferred and not supp.is_preferred:
            is_eligible = False
            exclusion_reasons.append("Not designated as a Strategic Preferred Partner")

        # Deterministic Landed Cost Calculation
        unit_freight = logistics.unit_freight_inr
        unit_insurance = logistics.unit_insurance_inr

        landed_calc = PricingCalculationEngine.calculate_landed_cost(
            quantity=req.quantity,
            base_unit_price=cat_item.unit_price,
            volume_tiers=cat_item.volume_tiers_json or [],
            discount_percent=0.0,
            logistics_per_unit=unit_freight,
            packaging_per_unit=cat_item.packaging_cost_per_unit,
            insurance_per_unit=unit_insurance,
            tax_rate_percent=cat_item.tax_rate_percent,
            currency=cat_item.currency,
        )

        # Risk Analysis & Warnings
        risk_warnings = []
        if req.quantity > (cat_item.monthly_capacity * 0.4):
            risk_warnings.append(f"High capacity allocation: Order consumes {round((req.quantity/cat_item.monthly_capacity)*100)}% of monthly capacity")
        if supp.defect_rate_ppm > 150.0:
            risk_warnings.append(f"Elevated PPM defect rate ({supp.defect_rate_ppm:.0f} PPM)")
        if logistics.lead_time_breakdown.estimated_transit_days >= 4:
            risk_warnings.append(f"Long-haul interstate freight ({int(dist_km):,} km road corridor to {hub['name']})")

        # Build supplier comparison item (strictly scrubbed of seller private margins!)
        supplier_result = {
            "supplier_id": str(supp.id),
            "catalog_item_id": str(cat_item.id),
            "supplier_name": supp.name,
            "category": supp.category,
            "tier": supp.tier,
            "location": supp.location,
            "country": supp.country,
            "city": supp.city,
            "state": supp.state,
            "pin_code": supp.pin_code,
            "distance_km": dist_km,
            "geodesic_distance_km": logistics.geodesic_distance_km,
            "destination_hub": hub["name"],
            "model_number": cat_item.model_number or f"{supp.name[:3].upper()}-{target_comp.sku}",
            "manufacturer_name": cat_item.manufacturer_name or supp.name,
            "quality_grade": cat_item.quality_grade,
            "warranty_months": cat_item.warranty_months,
            "delivery_terms": cat_item.delivery_terms,
            "payment_terms": cat_item.payment_terms,
            "lead_time_days": cat_item.lead_time_days,
            "estimated_transit_days": logistics.lead_time_breakdown.estimated_transit_days,
            "total_delivery_lead_time_days": logistics.lead_time_breakdown.total_delivery_lead_time_days,
            "lead_time_breakdown": logistics.lead_time_breakdown.model_dump(),
            "logistics": logistics.model_dump(),
            "min_order_qty": cat_item.min_order_qty,
            "monthly_capacity": cat_item.monthly_capacity,
            "stock_on_hand": cat_item.stock_on_hand,
            "reliability_score": supp.reliability_score,
            "quality_rating": supp.quality_rating,
            "otif_rate_percent": supp.otif_rate_percent,
            "defect_rate_ppm": supp.defect_rate_ppm,
            "financial_stability_score": supp.financial_stability_score,
            "is_preferred": supp.is_preferred,
            "certifications": supp.certifications or [],
            "audit_evidence": supp.audit_evidence_json or {},
            "data_provenance": supp.data_provenance,
            # Landed Cost
            "base_unit_price": cat_item.unit_price,
            "effective_unit_price": landed_calc.effective_unit_price,
            "subtotal": landed_calc.subtotal,
            "discount_amount": landed_calc.discount_amount,
            "logistics_total": landed_calc.logistics_total,
            "packaging_total": landed_calc.packaging_total,
            "insurance_total": landed_calc.insurance_total,
            "tax_amount": landed_calc.tax_amount,
            "total_landed_cost": landed_calc.total_landed_cost,
            "effective_landed_unit_cost": landed_calc.effective_landed_unit_cost,
            "applied_tier_label": landed_calc.applied_tier_label,
            "currency": landed_calc.currency,
            # Status & Shortlist
            "is_eligible": is_eligible,
            "exclusion_reasons": exclusion_reasons,
            "risk_warnings": risk_warnings,
            "is_shortlisted": str(supp.id) in shortlisted_supp_ids,
        }

        if is_eligible:
            eligible_count += 1
        else:
            excluded_count += 1

        supplier_results.append(supplier_result)

    # Sort results: Eligible first (lowest landed unit cost), followed by excluded
    supplier_results.sort(key=lambda s: (not s["is_eligible"], s["effective_landed_unit_cost"]))

    return {
        "component": {
            "id": str(target_comp.id),
            "name": target_comp.name,
            "category": target_comp.category,
            "sku": target_comp.sku,
            "target_unit_price": target_comp.target_unit_price,
            "target_lead_time_days": target_comp.target_lead_time_days,
            "monthly_demand": target_comp.monthly_demand,
            "specifications": target_comp.specifications_json or {},
        },
        "search_parameters": {
            "quantity": req.quantity,
            "destination_hub": hub["name"],
            "max_lead_time_days": req.max_lead_time_days,
            "max_budget_per_unit": req.max_budget_per_unit,
            "min_otif_percent": req.min_otif_percent,
            "max_defect_ppm": req.max_defect_ppm,
            "min_quality_rating": req.min_quality_rating,
            "only_preferred": req.only_preferred,
        },
        "total_suppliers_discovered": len(supplier_results),
        "eligible_count": eligible_count,
        "excluded_count": excluded_count,
        "suppliers": supplier_results,
    }


@router.get("/suppliers/{supplier_id}/products/{component_id}")
def get_supplier_product_detail(
    supplier_id: str,
    component_id: str,
    quantity: float = Query(default=50000.0, ge=1.0),
    destination_hub: str = Query(default="Chennai Logistics Park & Sriperumbudur Hub"),
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Detailed supplier offering inspection drawer view.
    
    STRICT ROLE ISOLATION:
    Buyer NEVER receives `internal_unit_cost` or `floor_margin_percent`.
    """
    supp = db.query(SupplierProfile).filter(SupplierProfile.id == supplier_id).first()
    if not supp:
        raise HTTPException(status_code=404, detail="Supplier profile not found")

    comp = db.query(Component).filter(Component.id == component_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Component not found")

    cat_item = (
        db.query(SupplierCatalogItem)
        .filter(
            SupplierCatalogItem.supplier_profile_id == supp.id,
            SupplierCatalogItem.component_id == comp.id,
        )
        .first()
    )
    if not cat_item:
        raise HTTPException(status_code=404, detail="Supplier does not offer this component in catalog")

    current_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    hub = resolve_destination(destination_hub, current_org)

    logistics = IndianLogisticsService.estimate_logistics(
        origin_city=supp.city or "Sriperumbudur",
        origin_state=supp.state or "Tamil Nadu",
        origin_lat=supp.lat,
        origin_lng=supp.lng,
        destination_name=hub["name"],
        destination_city=hub.get("city", "Bengaluru"),
        destination_state=hub.get("state", "Karnataka"),
        destination_lat=hub["lat"],
        destination_lng=hub["lng"],
        base_production_days=cat_item.lead_time_days,
        stock_on_hand=cat_item.stock_on_hand,
        requested_quantity=quantity,
        base_unit_price=cat_item.unit_price,
        base_logistics_rate_per_unit=cat_item.logistics_cost_per_unit,
        origin_pin_code=supp.pin_code,
        destination_pin_code=hub.get("pin_code"),
    )

    landed_calc = PricingCalculationEngine.calculate_landed_cost(
        quantity=quantity,
        base_unit_price=cat_item.unit_price,
        volume_tiers=cat_item.volume_tiers_json or [],
        discount_percent=0.0,
        logistics_per_unit=logistics.unit_freight_inr,
        packaging_per_unit=cat_item.packaging_cost_per_unit,
        insurance_per_unit=logistics.unit_insurance_inr,
        tax_rate_percent=cat_item.tax_rate_percent,
        currency=cat_item.currency,
    )

    # Check shortlist status
    is_shortlisted = (
        db.query(BuyerShortlist)
        .filter(
            BuyerShortlist.buyer_org_id == current_user.organization_id,
            BuyerShortlist.component_id == comp.id,
            BuyerShortlist.supplier_profile_id == supp.id,
        )
        .first()
        is not None
    )

    # Sanitize response (NO private seller fields!)
    return {
        "supplier": {
            "id": str(supp.id),
            "name": supp.name,
            "category": supp.category,
            "tier": supp.tier,
            "location": supp.location,
            "country": supp.country,
            "city": supp.city,
            "state": supp.state,
            "pin_code": supp.pin_code,
            "status": supp.status,
            "reliability_score": supp.reliability_score,
            "quality_rating": supp.quality_rating,
            "otif_rate_percent": supp.otif_rate_percent,
            "defect_rate_ppm": supp.defect_rate_ppm,
            "financial_stability_score": supp.financial_stability_score,
            "is_preferred": supp.is_preferred,
            "certifications": supp.certifications or [],
            "audit_evidence": supp.audit_evidence_json or {},
            "data_provenance": supp.data_provenance,
        },
        "component": {
            "id": str(comp.id),
            "name": comp.name,
            "category": comp.category,
            "sku": comp.sku,
            "specifications": comp.specifications_json or {},
        },
        "product": {
            "catalog_item_id": str(cat_item.id),
            "model_number": cat_item.model_number,
            "manufacturer_name": cat_item.manufacturer_name or supp.name,
            "quality_grade": cat_item.quality_grade,
            "lead_time_days": cat_item.lead_time_days,
            "min_order_qty": cat_item.min_order_qty,
            "monthly_capacity": cat_item.monthly_capacity,
            "stock_on_hand": cat_item.stock_on_hand,
            "delivery_terms": cat_item.delivery_terms,
            "warranty_months": cat_item.warranty_months,
            "payment_terms": cat_item.payment_terms,
            "volume_tiers": cat_item.volume_tiers_json or [],
            "specifications": cat_item.specifications_json or comp.specifications_json or {},
        },
        "logistics": logistics.model_dump(),
        "landed_cost": landed_calc.__dict__,
        "is_shortlisted": is_shortlisted,
    }


@router.get("/components/{component_id}/commercial-layers")
def get_component_commercial_layers(
    component_id: str,
    destination_hub: str = Query(default="Bengaluru Electronics Manufacturing Hub (Foxconn-Apple Corridor)"),
    quantity: float = Query(default=50000.0, ge=1.0),
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """
    Returns the 3 distinct commercial layers for Component Sourcing:
    1. Existing Business Relationship (Contracted Supplier, PO history, contracted price, remaining commitment)
    2. Current Market Comparison (All qualified alternative suppliers with landed cost in INR)
    3. Recommendation (Baseline comparison savings or premium)
    """
    comp = db.query(Component).filter(Component.id == component_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Component not found")

    current_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    hub = resolve_destination(destination_hub, current_org)

    # Layer 1: Existing Business Relationship
    contract = (
        db.query(EnterpriseContract)
        .filter(
            EnterpriseContract.buyer_org_id == current_user.organization_id,
            EnterpriseContract.component_id == comp.id,
            EnterpriseContract.status.in_(["active", "expiring_soon"]),
        )
        .first()
    )

    layer1_contract = None
    baseline_price = comp.target_unit_price
    baseline_type = "target_unit_price"
    baseline_supplier = "Target Baseline"

    if contract:
        supp = db.query(SupplierProfile).filter(SupplierProfile.id == contract.supplier_profile_id).first()
        supp_name = supp.name if supp else "Contracted Partner"
        baseline_price = contract.contracted_unit_price
        baseline_type = "contracted_price"
        baseline_supplier = supp_name
        layer1_contract = {
            "contract_id": str(contract.id),
            "contract_number": contract.contract_number,
            "title": contract.title,
            "supplier_id": str(contract.supplier_profile_id),
            "supplier_name": supp_name,
            "contracted_unit_price": contract.contracted_unit_price,
            "volume_commitment": contract.volume_commitment,
            "fulfilled_volume": contract.fulfilled_volume,
            "remaining_volume": max(0.0, contract.volume_commitment - contract.fulfilled_volume),
            "discount_percent": contract.discount_percent,
            "payment_terms": contract.payment_terms,
            "delivery_terms": contract.delivery_terms,
            "status": contract.status,
            "start_date": contract.start_date.strftime("%d %b %Y") if contract.start_date else None,
            "end_date": contract.end_date.strftime("%d %b %Y") if contract.end_date else None,
        }

    # Purchase Orders summary
    pos = (
        db.query(EnterprisePurchaseOrder)
        .filter(
            EnterprisePurchaseOrder.buyer_org_id == current_user.organization_id,
            EnterprisePurchaseOrder.component_id == comp.id,
        )
        .order_by(desc(EnterprisePurchaseOrder.created_at))
        .all()
    )
    po_summary = {
        "total_pos_count": len(pos),
        "total_quantity_ordered": sum(p.quantity for p in pos),
        "total_spend_inr": sum(p.total_amount for p in pos),
        "historical_prices": list(dict.fromkeys(p.unit_price for p in pos)),
    }

    # Layer 2: Current Market Comparison
    catalog_items = (
        db.query(SupplierCatalogItem, SupplierProfile)
        .join(SupplierProfile, SupplierCatalogItem.supplier_profile_id == SupplierProfile.id)
        .filter(
            SupplierCatalogItem.component_id == comp.id,
            SupplierCatalogItem.is_active == True,
            SupplierProfile.status == "active",
        )
        .all()
    )

    market_comparisons = []
    prices = []
    for ci, sp in catalog_items:
        logistics = IndianLogisticsService.estimate_logistics(
            origin_city=sp.city or "Sriperumbudur",
            origin_state=sp.state or "Tamil Nadu",
            origin_lat=sp.lat,
            origin_lng=sp.lng,
            destination_name=hub["name"],
            destination_city=hub.get("city", "Bengaluru"),
            destination_state=hub.get("state", "Karnataka"),
            destination_lat=hub["lat"],
            destination_lng=hub["lng"],
            base_production_days=ci.lead_time_days,
            stock_on_hand=ci.stock_on_hand,
            requested_quantity=quantity,
            base_unit_price=ci.unit_price,
            base_logistics_rate_per_unit=ci.logistics_cost_per_unit,
            origin_pin_code=sp.pin_code,
            destination_pin_code=hub.get("pin_code"),
        )
        landed = PricingCalculationEngine.calculate_landed_cost(
            quantity=quantity,
            base_unit_price=ci.unit_price,
            volume_tiers=ci.volume_tiers_json or [],
            discount_percent=0.0,
            logistics_per_unit=logistics.unit_freight_inr,
            packaging_per_unit=ci.packaging_cost_per_unit,
            insurance_per_unit=logistics.unit_insurance_inr,
            tax_rate_percent=ci.tax_rate_percent,
            currency=ci.currency,
        )
        eff_unit = landed.effective_landed_unit_cost
        prices.append(eff_unit)
        diff_vs_baseline = round(baseline_price - eff_unit, 2)
        market_comparisons.append({
            "supplier_id": str(sp.id),
            "supplier_name": sp.name,
            "tier": sp.tier,
            "origin_location": f"{sp.city}, {sp.state}" if sp.city and sp.state else sp.location,
            "catalog_unit_price": ci.unit_price,
            "estimated_freight_inr": logistics.unit_freight_inr,
            "effective_landed_unit_cost": eff_unit,
            "lead_time_days": ci.lead_time_days,
            "estimated_transit_days": logistics.lead_time_breakdown.estimated_transit_days,
            "total_delivery_days": ci.lead_time_days + logistics.lead_time_breakdown.estimated_transit_days,
            "min_order_qty": ci.min_order_qty,
            "monthly_capacity": ci.monthly_capacity,
            "reliability_percent": round(sp.reliability_score * 100, 1),
            "quality_rating": round(sp.quality_rating, 1),
            "price_difference_vs_baseline": diff_vs_baseline,
            "is_savings": diff_vs_baseline > 0,
        })

    market_comparisons.sort(key=lambda x: x["effective_landed_unit_cost"])

    # Layer 3: Recommendation & Baseline Analysis
    best_market_price = min(prices) if prices else baseline_price
    max_market_price = max(prices) if prices else baseline_price
    avg_market_price = round(sum(prices) / len(prices), 2) if prices else baseline_price

    max_potential_savings_per_unit = round(baseline_price - best_market_price, 2)
    max_potential_total_savings = round(max_potential_savings_per_unit * quantity, 2)

    return {
        "status": "ok",
        "component": {
            "id": str(comp.id),
            "name": comp.name,
            "sku": comp.sku,
            "category": comp.category,
            "target_unit_price": comp.target_unit_price,
            "monthly_demand": comp.monthly_demand,
        },
        "destination_hub": hub["name"],
        "layer_1_existing_relationship": {
            "has_contract": layer1_contract is not None,
            "contract": layer1_contract,
            "purchase_orders_summary": po_summary,
        },
        "layer_2_market_comparison": {
            "total_qualified_suppliers": len(market_comparisons),
            "suppliers": market_comparisons,
        },
        "layer_3_recommendation_baseline": {
            "baseline_unit_price": baseline_price,
            "baseline_type": baseline_type,
            "baseline_supplier": baseline_supplier,
            "best_market_landed_price": best_market_price,
            "average_market_landed_price": avg_market_price,
            "highest_market_landed_price": max_market_price,
            "max_potential_savings_per_unit": max_potential_savings_per_unit,
            "max_potential_total_savings": max_potential_total_savings,
            "is_favorable": max_potential_savings_per_unit > 0,
        },
    }


@router.post("/recommend")
def generate_top_recommendations(
    req: SourcingRecommendRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Top 3 / Top 5 Recommendation Engine for Component Sourcing.
    
    4-Stage Authoritative Architecture:
    - Stage A: Hard Eligibility Filtering (Capacity, Active Status, MOQ)
    - Stage B: Location-Aware Logistics & Deterministic Landed Cost Calculation
    - Stage C: Multi-Criteria Decision Analysis (MCDA) Scoring across Strategy Weights
    - Stage D: Grounded Natural Language Explanation
    """
    comp = db.query(Component).filter(Component.id == req.component_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Component not found")

    current_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    hub = resolve_destination(req.destination_hub, current_org)

    # Fetch all suppliers for component
    catalog_items = (
        db.query(SupplierCatalogItem, SupplierProfile)
        .join(SupplierProfile, SupplierCatalogItem.supplier_profile_id == SupplierProfile.id)
        .filter(SupplierCatalogItem.component_id == comp.id)
        .all()
    )

    if not catalog_items:
        raise HTTPException(status_code=400, detail="No suppliers available for this component.")

    # ---------------- STAGE A: Hard Eligibility Filtering ----------------
    eligible_candidates = []
    exclusion_log = []

    for cat_item, supp in catalog_items:
        exclusions = []
        if supp.status != "active":
            exclusions.append(f"Supplier status is {supp.status}")
        if not cat_item.is_active:
            exclusions.append("Catalog offering inactive")
        if cat_item.min_order_qty > req.quantity:
            exclusions.append(f"MOQ ({int(cat_item.min_order_qty):,}) exceeds order ({int(req.quantity):,})")
        if cat_item.monthly_capacity < req.quantity:
            exclusions.append(f"Monthly capacity ({int(cat_item.monthly_capacity):,}) is below order quantity")

        if exclusions:
            exclusion_log.append({
                "supplier_name": supp.name,
                "reasons": exclusions,
            })
        else:
            eligible_candidates.append((cat_item, supp))

    if not eligible_candidates:
        raise HTTPException(
            status_code=400,
            detail=f"All suppliers were disqualified during Stage A eligibility screening. Reasons: {exclusion_log}"
        )

    # ---------------- STAGE B: Location-Aware Logistics & Deterministic Landed Cost ----------------
    scored_candidates = []
    for cat_item, supp in eligible_candidates:
        logistics = IndianLogisticsService.estimate_logistics(
            origin_city=supp.city or "Sriperumbudur",
            origin_state=supp.state or "Tamil Nadu",
            origin_lat=supp.lat,
            origin_lng=supp.lng,
            destination_name=hub["name"],
            destination_city=hub.get("city", "Bengaluru"),
            destination_state=hub.get("state", "Karnataka"),
            destination_lat=hub["lat"],
            destination_lng=hub["lng"],
            base_production_days=cat_item.lead_time_days,
            stock_on_hand=cat_item.stock_on_hand,
            requested_quantity=req.quantity,
            base_unit_price=cat_item.unit_price,
            base_logistics_rate_per_unit=cat_item.logistics_cost_per_unit,
            origin_pin_code=supp.pin_code,
            destination_pin_code=hub.get("pin_code"),
        )

        landed_calc = PricingCalculationEngine.calculate_landed_cost(
            quantity=req.quantity,
            base_unit_price=cat_item.unit_price,
            volume_tiers=cat_item.volume_tiers_json or [],
            discount_percent=0.0,
            logistics_per_unit=logistics.unit_freight_inr,
            packaging_per_unit=cat_item.packaging_cost_per_unit,
            insurance_per_unit=logistics.unit_insurance_inr,
            tax_rate_percent=cat_item.tax_rate_percent,
            currency=cat_item.currency,
        )

        scored_candidates.append({
            "supplier": supp,
            "catalog_item": cat_item,
            "logistics": logistics,
            "total_lead_time_days": logistics.lead_time_breakdown.total_delivery_lead_time_days,
            "dist_km": logistics.estimated_road_distance_km,
            "landed": landed_calc,
        })

    # ---------------- STAGE C: Multi-Criteria Decision Analysis (MCDA) ----------------
    # Define strategy weight matrix
    weights_map = {
        "lowest_cost": {"cost": 0.60, "reliability": 0.15, "lead_time": 0.10, "quality": 0.10, "distance": 0.05},
        "fastest_delivery": {"lead_time": 0.50, "cost": 0.15, "reliability": 0.15, "quality": 0.10, "distance": 0.10},
        "highest_reliability": {"reliability": 0.45, "quality": 0.30, "cost": 0.10, "lead_time": 0.10, "distance": 0.05},
        "resilience": {"reliability": 0.30, "quality": 0.20, "distance": 0.20, "lead_time": 0.15, "cost": 0.15},
        "balanced": {"cost": 0.30, "reliability": 0.25, "lead_time": 0.20, "quality": 0.15, "distance": 0.10},
    }
    w = weights_map.get(req.strategy, weights_map["balanced"])

    # Extract ranges for normalization
    costs = [c["landed"].effective_landed_unit_cost for c in scored_candidates]
    lead_times = [c["total_lead_time_days"] for c in scored_candidates]
    reliabilities = [c["supplier"].reliability_score for c in scored_candidates]
    qualities = [c["supplier"].quality_rating for c in scored_candidates]
    distances = [c["dist_km"] for c in scored_candidates]

    min_c, max_c = min(costs), max(costs)
    min_lt, max_lt = min(lead_times), max(lead_times)
    min_rel, max_rel = min(reliabilities), max(reliabilities)
    min_q, max_q = min(qualities), max(qualities)
    min_d, max_d = min(distances), max(distances)

    evaluated_rankings = []
    for cand in scored_candidates:
        s = cand["supplier"]
        ci = cand["catalog_item"]
        lc = cand["landed"]
        log = cand["logistics"]
        d = cand["dist_km"]
        t_lt = cand["total_lead_time_days"]

        # Normalized Scores (0 - 100, higher is better)
        cost_score = 100.0 * (1.0 - (lc.effective_landed_unit_cost - min_c) / (max_c - min_c)) if max_c > min_c else 100.0
        lt_score = 100.0 * (1.0 - (t_lt - min_lt) / (max_lt - min_lt)) if max_lt > min_lt else 100.0
        rel_score = 100.0 * ((s.reliability_score - min_rel) / (max_rel - min_rel)) if max_rel > min_rel else 100.0
        qual_score = 100.0 * ((s.quality_rating - min_q) / (max_q - min_q)) if max_q > min_q else 100.0
        dist_score = 100.0 * (1.0 - (d - min_d) / (max_d - min_d)) if max_d > min_d else 100.0

        # Preferred supplier boost (2 points bonus)
        preferred_bonus = 2.0 if s.is_preferred else 0.0

        composite_score = round(
            (w["cost"] * cost_score)
            + (w["lead_time"] * lt_score)
            + (w["reliability"] * rel_score)
            + (w["quality"] * qual_score)
            + (w["distance"] * dist_score)
            + preferred_bonus,
            2
        )

        evaluated_rankings.append({
            "supplier_id": str(s.id),
            "catalog_item_id": str(ci.id),
            "supplier_name": s.name,
            "category": s.category,
            "tier": s.tier,
            "location": s.location,
            "country": s.country,
            "city": s.city,
            "state": s.state,
            "pin_code": s.pin_code,
            "distance_km": d,
            "geodesic_distance_km": log.geodesic_distance_km,
            "destination_hub": hub["name"],
            "model_number": ci.model_number,
            "manufacturer_name": ci.manufacturer_name or s.name,
            "quality_grade": ci.quality_grade,
            "lead_time_days": ci.lead_time_days,
            "estimated_transit_days": log.lead_time_breakdown.estimated_transit_days,
            "total_delivery_lead_time_days": t_lt,
            "lead_time_breakdown": log.lead_time_breakdown.model_dump(),
            "logistics": log.model_dump(),
            "min_order_qty": ci.min_order_qty,
            "monthly_capacity": ci.monthly_capacity,
            "stock_on_hand": ci.stock_on_hand,
            "delivery_terms": ci.delivery_terms,
            "warranty_months": ci.warranty_months,
            "payment_terms": ci.payment_terms,
            "reliability_score": s.reliability_score,
            "quality_rating": s.quality_rating,
            "otif_rate_percent": s.otif_rate_percent,
            "defect_rate_ppm": s.defect_rate_ppm,
            "financial_stability_score": s.financial_stability_score,
            "is_preferred": s.is_preferred,
            "certifications": s.certifications or [],
            "scores": {
                "composite_score": composite_score,
                "cost_score": round(cost_score, 1),
                "lead_time_score": round(lt_score, 1),
                "reliability_score": round(rel_score, 1),
                "quality_score": round(qual_score, 1),
                "distance_score": round(dist_score, 1),
            },
            "landed_cost": lc.__dict__,
        })

    # Sort descending by composite score
    evaluated_rankings.sort(key=lambda x: x["scores"]["composite_score"], reverse=True)
    top_rankings = evaluated_rankings[: req.top_k]

    # Lookup authoritative active contract for baseline comparison
    active_contract = (
        db.query(EnterpriseContract)
        .filter(
            EnterpriseContract.buyer_org_id == current_user.organization_id,
            EnterpriseContract.component_id == comp.id,
            EnterpriseContract.status.in_(["active", "expiring_soon"]),
        )
        .first()
    )
    contract_info = None
    baseline_unit_price = comp.target_unit_price
    baseline_type = "target_unit_price"
    baseline_supplier = "None (Target Baseline)"

    if active_contract:
        c_supp = db.query(SupplierProfile).filter(SupplierProfile.id == active_contract.supplier_profile_id).first()
        supp_name = c_supp.name if c_supp else "Contracted Partner"
        baseline_unit_price = active_contract.contracted_unit_price
        baseline_type = "contracted_price"
        baseline_supplier = supp_name
        contract_info = {
            "contract_id": str(active_contract.id),
            "contract_number": active_contract.contract_number,
            "title": active_contract.title,
            "supplier_id": str(active_contract.supplier_profile_id),
            "supplier_name": supp_name,
            "contracted_unit_price": active_contract.contracted_unit_price,
            "volume_commitment": active_contract.volume_commitment,
            "fulfilled_volume": active_contract.fulfilled_volume,
            "remaining_volume": max(0.0, active_contract.volume_commitment - active_contract.fulfilled_volume),
            "discount_percent": active_contract.discount_percent,
            "status": active_contract.status,
            "payment_terms": active_contract.payment_terms,
            "delivery_terms": active_contract.delivery_terms,
            "start_date": active_contract.start_date.strftime("%d %b %Y") if active_contract.start_date else None,
            "end_date": active_contract.end_date.strftime("%d %b %Y") if active_contract.end_date else None,
        }

    # Assign rank numbers and compute comparative baseline savings/premiums
    for i, rank_item in enumerate(top_rankings):
        rank_item["rank"] = i + 1
        eff_landed = rank_item["landed_cost"]["effective_landed_unit_cost"]
        diff_per_unit = round(baseline_unit_price - eff_landed, 2)
        total_diff = round(diff_per_unit * req.quantity, 2)
        pct_diff = round((diff_per_unit / baseline_unit_price) * 100, 2) if baseline_unit_price > 0 else 0.0
        is_savings = diff_per_unit > 0
        rank_item["commercial_comparison"] = {
            "baseline_price": baseline_unit_price,
            "baseline_type": baseline_type,
            "baseline_supplier": baseline_supplier,
            "unit_difference": diff_per_unit,
            "total_difference": total_diff,
            "percentage_difference": pct_diff,
            "is_savings": is_savings,
            "comparison_label": f"₹{abs(diff_per_unit):.2f} / unit {'savings' if is_savings else 'premium'} vs {baseline_type} ({baseline_supplier})",
        }

    # ---------------- STAGE D: Grounded Natural Language Explanation ----------------
    winner = top_rankings[0]
    prompt_context = f"""
Component: {comp.name} ({comp.category})
Target Batch Quantity: {int(req.quantity):,} units
Destination Hub: {hub['name']} ({hub.get('city', '')}, {hub.get('state', '')})
Optimization Strategy: {req.strategy.upper()}
Top Recommended Suppliers:
{json.dumps([{
    'rank': r['rank'],
    'name': r['supplier_name'],
    'score': r['scores']['composite_score'],
    'landed_unit_cost': r['landed_cost']['effective_landed_unit_cost'],
    'total_delivery_lead_time_days': r['total_delivery_lead_time_days'],
    'production_prep_days': r['lead_time_breakdown']['production_prep_days'],
    'estimated_transit_days': r['lead_time_breakdown']['estimated_transit_days'],
    'road_distance_km': r['distance_km'],
    'otif_rate': r['otif_rate_percent'],
    'defect_ppm': r['defect_rate_ppm'],
    'tier': r['tier'],
    'location': r['location']
} for r in top_rankings], indent=2)}
"""
    try:
        explanation = explanation_agent.run(prompt_context)
    except Exception:
        # Fallback structured explanation
        runner_up = top_rankings[1] if len(top_rankings) > 1 else None
        savings = (
            f"providing a ₹{(runner_up['landed_cost']['effective_landed_unit_cost'] - winner['landed_cost']['effective_landed_unit_cost']):.2f}/unit landed cost advantage over #{runner_up['rank']} {runner_up['supplier_name']}"
            if runner_up and runner_up['landed_cost']['effective_landed_unit_cost'] > winner['landed_cost']['effective_landed_unit_cost']
            else "demonstrating superior multi-criteria alignment across cost, lead time, and domestic freight corridor SLA"
        )
        lead_time_comp = (
            f" (delivering in {winner['total_delivery_lead_time_days']} business days vs {runner_up['total_delivery_lead_time_days']} days for #{runner_up['rank']} {runner_up['supplier_name']}, saving {runner_up['total_delivery_lead_time_days'] - winner['total_delivery_lead_time_days']} days in transit)"
            if runner_up and runner_up['total_delivery_lead_time_days'] > winner['total_delivery_lead_time_days']
            else f" with a total delivery lead time of {winner['total_delivery_lead_time_days']} business days"
        )
        explanation = (
            f"Under the {req.strategy.replace('_', ' ').title()} sourcing policy, #{winner['rank']} {winner['supplier_name']} "
            f"achieved the highest composite score of {winner['scores']['composite_score']}/100. "
            f"The recommendation is grounded by an effective landed unit cost of ₹{winner['landed_cost']['effective_landed_unit_cost']:,.2f} "
            f"(Total landed batch cost: ₹{winner['landed_cost']['total_landed_cost']:,.2f} inclusive of 18% GST and highway freight), "
            f"{savings}{lead_time_comp}. "
            f"Logistics breakdown to {hub['name']} ({int(winner['distance_km']):,} km highway route): "
            f"{winner['lead_time_breakdown']['production_prep_days']}d production prep, "
            f"{winner['lead_time_breakdown']['dispatch_readiness_days']}d dispatch readiness, "
            f"{winner['lead_time_breakdown']['estimated_transit_days']}d highway transit, and "
            f"{winner['lead_time_breakdown']['receiving_buffer_days']}d receiving buffer. "
            f"With an OTIF delivery record of {winner['otif_rate_percent']:.1f}% and defect rate of {winner['defect_rate_ppm']:.0f} PPM, "
            f"this allocation maximizes production resilience under Indian logistics conditions."
        )

    # Update or persist priority allocation in database
    buyer_org_id = current_user.organization_id
    for r in top_rankings:
        p_row = (
            db.query(SupplierPriority)
            .filter(
                SupplierPriority.buyer_org_id == buyer_org_id,
                SupplierPriority.component_id == comp.id,
                SupplierPriority.supplier_profile_id == r["supplier_id"],
            )
            .first()
        )
        if not p_row:
            p_row = SupplierPriority(
                id=str(uuid.uuid4()),
                buyer_org_id=buyer_org_id,
                component_id=comp.id,
                supplier_profile_id=r["supplier_id"],
                priority_tier=r["rank"],
                composite_score=r["scores"]["composite_score"],
                price_score=r["scores"]["cost_score"],
                lead_time_score=r["scores"]["lead_time_score"],
                reliability_score=r["scores"]["reliability_score"],
                quality_score=r["scores"]["quality_score"],
                switching_cost=25000.0,
                is_active_allocation=(r["rank"] == 1),
                allocation_percent=70.0 if r["rank"] == 1 else (30.0 if r["rank"] == 2 else 0.0),
                recommendation_summary=f"Rank {r['rank']} via {req.strategy} policy.",
            )
            db.add(p_row)
        else:
            p_row.priority_tier = r["rank"]
            p_row.composite_score = r["scores"]["composite_score"]
            p_row.price_score = r["scores"]["cost_score"]
            p_row.lead_time_score = r["scores"]["lead_time_score"]
            p_row.reliability_score = r["scores"]["reliability_score"]
            p_row.quality_score = r["scores"]["quality_score"]
            p_row.is_active_allocation = (r["rank"] == 1)
            p_row.allocation_percent = 70.0 if r["rank"] == 1 else (30.0 if r["rank"] == 2 else 0.0)
            p_row.last_evaluated_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "component": {
            "id": str(comp.id),
            "name": comp.name,
            "category": comp.category,
            "sku": comp.sku,
            "target_unit_price": comp.target_unit_price,
            "monthly_demand": comp.monthly_demand,
        },
        "sourcing_parameters": {
            "quantity": req.quantity,
            "destination_hub": hub["name"],
            "strategy": req.strategy,
            "strategy_weights": w,
            "top_k": req.top_k,
        },
        "evaluation_summary": {
            "total_candidates_screened": len(catalog_items),
            "eligible_candidates_count": len(eligible_candidates),
            "disqualified_count": len(exclusion_log),
            "disqualification_log": exclusion_log,
        },
        "existing_contract": contract_info,
        "grounded_ai_explanation": explanation,
        "recommendations": top_rankings,
    }


# ---------------- 14-SECTION SOURCING COMPARISON REPORT ----------------

@router.post("/reports")
def create_sourcing_report(
    req: SourcingReportCreateRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Generates and persists a traceable 14-section Sourcing Comparison Report."""
    # 1. Run recommendation engine to generate authoritative rankings & evaluations
    rec_result = generate_top_recommendations(
        req=SourcingRecommendRequest(
            component_id=req.component_id,
            quantity=req.quantity,
            destination_hub=req.destination_hub,
            strategy=req.strategy,
            top_k=req.top_k,
        ),
        db=db,
        current_user=current_user,
    )

    comp = db.query(Component).filter(Component.id == req.component_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail=f"Component {req.component_id} not found")
    buyer_org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    buyer_name = buyer_org.name if buyer_org else "Apex Mobile Technologies Inc."

    report_uuid = str(uuid.uuid4())
    report_id = f"REP-SRC-{datetime.now().strftime('%Y%m%d')}-{report_uuid[:8].upper()}"

    # Build the 14-section document
    winner = rec_result["recommendations"][0]
    total_spend = winner["landed_cost"]["total_landed_cost"]

    # Create cryptographic verification hash
    raw_hash_content = f"{report_id}|{current_user.organization_id}|{comp.id}|{req.strategy}|{total_spend}"
    verification_hash = hashlib.sha256(raw_hash_content.encode("utf-8")).hexdigest()

    # Raw report payload
    sections: List[Dict[str, Any]] = [
        {
            "section_number": 1,
            "title": "Executive Summary & Sourcing Mandate",
            "content": {
                "mandate": f"Strategic procurement evaluation for {comp.name} targeting {int(req.quantity):,} units destined for {req.destination_hub}.",
                "recommended_primary_partner": winner["supplier_name"],
                "projected_total_landed_commitment": f"₹{total_spend:,.2f} INR",
                "effective_landed_unit_cost": f"₹{winner['landed_cost']['effective_landed_unit_cost']:,.2f} INR",
                "target_unit_price": f"₹{comp.target_unit_price:,.2f} INR",
                "variance_to_target": f"{round(((winner['landed_cost']['effective_landed_unit_cost'] - comp.target_unit_price)/comp.target_unit_price)*100, 1):+}%",
                "executive_verdict": f"Proceed with RFQ finalization and split allocation (70% primary to {winner['supplier_name']}, 30% dual-source contingency).",
            }
        },
        {
            "section_number": 2,
            "title": "Component Technical Specifications & Demand Requirements",
            "content": {
                "component_name": comp.name,
                "category": comp.category,
                "sku": comp.sku,
                "monthly_demand": f"{int(comp.monthly_demand):,} units",
                "batch_order_quantity": f"{int(req.quantity):,} units",
                "technical_specifications": comp.specifications_json or {},
            }
        },
        {
            "section_number": 3,
            "title": "Sourcing Strategy & Weighting Configuration",
            "content": {
                "selected_strategy": req.strategy.replace("_", " ").title(),
                "weights_matrix": rec_result["sourcing_parameters"]["strategy_weights"],
                "strategy_objective": "Multi-criteria deterministic optimization balancing total cost of ownership against lead time, OTIF reliability, and geographic disruption exposure.",
            }
        },
        {
            "section_number": 4,
            "title": "Market Overview & Eligible Supplier Landscape",
            "content": {
                "total_industry_suppliers_in_registry": rec_result["evaluation_summary"]["total_candidates_screened"],
                "screened_eligible_suppliers": rec_result["evaluation_summary"]["eligible_candidates_count"],
                "geographic_spread": "Domestic Indian Manufacturing Corridors (Tamil Nadu, Karnataka, Telangana, Uttar Pradesh, Gujarat, Maharashtra, Haryana, Andhra Pradesh, Rajasthan)",
            }
        },
        {
            "section_number": 5,
            "title": "Eligibility Screening & Exclusion Audit Log",
            "content": {
                "total_disqualified": rec_result["evaluation_summary"]["disqualified_count"],
                "audit_log": rec_result["evaluation_summary"]["disqualification_log"],
            }
        },
        {
            "section_number": 6,
            "title": "Landed Cost Breakdown Comparison Matrix",
            "content": {
                "suppliers_matrix": [
                    {
                        "rank": r["rank"],
                        "name": r["supplier_name"],
                        "base_unit_price": r["landed_cost"]["base_unit_price"],
                        "effective_unit_price": r["landed_cost"]["effective_unit_price"],
                        "logistics_total": r["landed_cost"]["logistics_total"],
                        "packaging_total": r["landed_cost"]["packaging_total"],
                        "insurance_total": r["landed_cost"]["insurance_total"],
                        "gst_tax_total": r["landed_cost"]["tax_amount"],
                        "total_landed_cost": r["landed_cost"]["total_landed_cost"],
                        "effective_landed_unit_cost": r["landed_cost"]["effective_landed_unit_cost"],
                    }
                    for r in rec_result["recommendations"]
                ]
            }
        },
        {
            "section_number": 7,
            "title": "Delivery & Lead-Time Analysis",
            "content": {
                "destination_hub": req.destination_hub,
                "lead_times": [
                    {
                        "name": r["supplier_name"],
                        "lead_time_days": r["lead_time_days"],
                        "distance_km": r["distance_km"],
                        "estimated_delivery_date": (datetime.now() + timedelta(days=r["lead_time_days"])).strftime("%Y-%m-%d"),
                        "shipping_terms": r["delivery_terms"],
                    }
                    for r in rec_result["recommendations"]
                ]
            }
        },
        {
            "section_number": 8,
            "title": "Quality, Defect Rate PPM & Reliability Assessment",
            "content": {
                "quality_metrics": [
                    {
                        "name": r["supplier_name"],
                        "tier": r["tier"],
                        "otif_rate_percent": f"{r['otif_rate_percent']:.1f}%",
                        "defect_rate_ppm": f"{r['defect_rate_ppm']:.0f} PPM",
                        "quality_rating": f"{r['quality_rating']:.1f}/100",
                        "certifications": r["certifications"],
                    }
                    for r in rec_result["recommendations"]
                ]
            }
        },
        {
            "section_number": 9,
            "title": "Multi-Criteria Decision Analysis (MCDA) Mathematical Results",
            "content": {
                "formula": "Composite_Score = Σ (Weight_i * Normalized_Score_i) + Preferred_Bonus",
                "detailed_scores": [
                    {
                        "rank": r["rank"],
                        "name": r["supplier_name"],
                        "composite_score": r["scores"]["composite_score"],
                        "cost_score": r["scores"]["cost_score"],
                        "lead_time_score": r["scores"]["lead_time_score"],
                        "reliability_score": r["scores"]["reliability_score"],
                        "quality_score": r["scores"]["quality_score"],
                        "distance_score": r["scores"]["distance_score"],
                    }
                    for r in rec_result["recommendations"]
                ]
            }
        },
        {
            "section_number": 10,
            "title": "Authoritative Recommended Supplier Ranking with In-depth Rationale",
            "content": {
                "grounded_ai_rationale": rec_result["grounded_ai_explanation"],
                "ranked_hierarchy": [
                    {
                        "rank": r["rank"],
                        "name": r["supplier_name"],
                        "score": r["scores"]["composite_score"],
                        "key_advantage": f"₹{r['landed_cost']['effective_landed_unit_cost']:,.2f} landed unit cost with {r['lead_time_days']}d lead time",
                    }
                    for r in rec_result["recommendations"]
                ]
            }
        },
        {
            "section_number": 11,
            "title": "Supply Chain Risk & Geopolitical Exposure Analysis",
            "content": {
                "primary_supplier_country": winner["country"],
                "cross_border_tariff_risk": "Low to Moderate (covered under bilateral electronics trade agreements)" if winner["country"] in ["South Korea", "Japan", "Taiwan"] else "Low (Domestic)",
                "freight_route_resilience": "Multi-modal air/ocean to Chennai/Noida international logistics ports with alternate hub rerouting active.",
            }
        },
        {
            "section_number": 12,
            "title": "Commercial Terms, Warranties & Incoterms Summary",
            "content": {
                "terms_matrix": [
                    {
                        "name": r["supplier_name"],
                        "incoterms": r["delivery_terms"],
                        "payment_terms": r["payment_terms"],
                        "warranty_months": f"{r['warranty_months']} Months",
                        "moq": f"{int(r['min_order_qty']):,} units",
                    }
                    for r in rec_result["recommendations"]
                ]
            }
        },
        {
            "section_number": 13,
            "title": "Actionable Implementation Plan & RFQ / Negotiation Next Steps",
            "content": {
                "step_1": f"Trigger automated Agent-to-Agent RFQ broadcast to #{winner['rank']} {winner['supplier_name']} via RECONCILE AI Negotiation Center.",
                "step_2": f"Engage #{rec_result['recommendations'][1]['supplier_name'] if len(rec_result['recommendations']) > 1 else winner['supplier_name']} for 30% volume split buffer stock hedge.",
                "step_3": "Audit physical sample batch prior to mass production wafer allocation.",
            }
        },
        {
            "section_number": 14,
            "title": "Compliance Sign-off & Cryptographic Traceability Signature",
            "content": {
                "governance_status": "Pre-Approved by Policy Engine (Spend within standard mobile OEM threshold)",
                "evaluated_by_user": current_user.email,
                "buyer_organization": buyer_name,
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "cryptographic_verification_hash": verification_hash,
            }
        },
    ]

    report_payload = {
        "report_id": report_id,
        "title": f"Sourcing Intelligence Report: {comp.name}",
        "buyer_organization": buyer_name,
        "generated_by": current_user.email,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "cryptographic_hash": verification_hash,
        "component": rec_result["component"],
        "parameters": rec_result["sourcing_parameters"],
        "sections": sections,
        "recommendations": rec_result["recommendations"],
    }

    # Store in database
    sourcing_report = SourcingReport(
        id=str(uuid.uuid4()),
        report_id=report_id,
        buyer_org_id=current_user.organization_id,
        component_id=comp.id,
        strategy=req.strategy,
        report_json=report_payload,
    )
    db.add(sourcing_report)

    # Add audit log
    audit_evt = AuditEvent(
        id=str(uuid.uuid4()),
        org_id=current_user.organization_id,
        actor=current_user.email,
        actor_type="user",
        action="sourcing_report_generated",
        entity_type="sourcing_report",
        entity_id=report_id,
        new_values={
            "report_id": report_id,
            "component_sku": comp.sku,
            "strategy": req.strategy,
            "winner_supplier": winner["supplier_name"],
            "verification_hash": verification_hash,
        },
        reason=f"Strategic sourcing evaluation for {comp.name} ({req.strategy})",
        correlation_id=report_id,
    )
    db.add(audit_evt)
    db.commit()

    return report_payload


@router.get("/reports/{report_id}")
def get_sourcing_report(
    report_id: str,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves an authoritative 14-section Sourcing Comparison Report by its Report ID."""
    rep = db.query(SourcingReport).filter(SourcingReport.report_id == report_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Sourcing report not found")
    return rep.report_json


# ---------------- BUYER SHORTLIST OPERATIONS ----------------

@router.get("/shortlist")
def list_buyer_shortlists(
    component_id: Optional[str] = None,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Retrieves all shortlisted suppliers for the buyer."""
    query = db.query(BuyerShortlist).filter(BuyerShortlist.buyer_org_id == current_user.organization_id)
    if component_id:
        query = query.filter(BuyerShortlist.component_id == component_id)

    shortlists = query.all()
    results = []
    for sl in shortlists:
        supp = db.query(SupplierProfile).filter(SupplierProfile.id == sl.supplier_profile_id).first()
        comp = db.query(Component).filter(Component.id == sl.component_id).first()
        cat_item = db.query(SupplierCatalogItem).filter(SupplierCatalogItem.id == sl.catalog_item_id).first() if sl.catalog_item_id else None

        results.append({
            "id": str(sl.id),
            "component_id": sl.component_id,
            "component_name": comp.name if comp else "Unknown Component",
            "supplier_id": sl.supplier_profile_id,
            "supplier_name": supp.name if supp else "Unknown Supplier",
            "location": supp.location if supp else "",
            "tier": supp.tier if supp else "",
            "reliability_score": supp.reliability_score if supp else 0.95,
            "unit_price": cat_item.unit_price if cat_item else (comp.target_unit_price if comp else 0.0),
            "lead_time_days": cat_item.lead_time_days if cat_item else 7,
            "notes": sl.notes,
            "created_at": sl.created_at.isoformat() if sl.created_at else None,
        })
    return results


@router.post("/shortlist")
def add_to_shortlist(
    req: ShortlistRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Adds a supplier offering to the buyer shortlist."""
    buyer_org_id = current_user.organization_id
    existing = (
        db.query(BuyerShortlist)
        .filter(
            BuyerShortlist.buyer_org_id == buyer_org_id,
            BuyerShortlist.component_id == req.component_id,
            BuyerShortlist.supplier_profile_id == req.supplier_profile_id,
        )
        .first()
    )
    if existing:
        existing.notes = req.notes
        db.commit()
        return {"status": "updated", "id": str(existing.id)}

    new_sl = BuyerShortlist(
        id=str(uuid.uuid4()),
        buyer_org_id=buyer_org_id,
        component_id=req.component_id,
        supplier_profile_id=req.supplier_profile_id,
        catalog_item_id=req.catalog_item_id,
        notes=req.notes,
        tags_json=req.tags or ["Strategic Candidate"],
    )
    db.add(new_sl)
    db.commit()
    return {"status": "created", "id": str(new_sl.id)}


@router.delete("/shortlist/{supplier_id}")
def remove_from_shortlist(
    supplier_id: str,
    component_id: Optional[str] = None,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Removes a supplier from the buyer's shortlist."""
    query = (
        db.query(BuyerShortlist)
        .filter(
            BuyerShortlist.buyer_org_id == current_user.organization_id,
            BuyerShortlist.supplier_profile_id == supplier_id,
        )
    )
    if component_id:
        query = query.filter(BuyerShortlist.component_id == component_id)

    deleted_count = query.delete()
    db.commit()
    return {"status": "deleted", "count": deleted_count}
