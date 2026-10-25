"""Supplier Performance Scorecard, MCDA Priority Weights, and Onboarding Router.

Enables dynamic priority weight sliders, historical OTIF/Quality trends,
switching cost analysis, concentration exposure detection, and onboarding workflows.
"""

from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, cast, String

from app.db.session import get_db
from app.models.enterprise import (
    SupplierProfile,
    SupplierCatalog,
    SupplierPriority,
    Component,
    PriorityWeights,
    SupplierPerformanceRecord,
    SupplierOnboardingRequest,
    Organization,
    AuditEvent,
)
from app.services.supplier_scorecard_engine import SupplierScorecardEngine
from app.services.pricing_calculation_engine import PricingCalculationEngine


router = APIRouter(prefix="/supplier-scorecards", tags=["Supplier Scorecards & Intelligence"])


# --- Schemas ---

class PriorityWeightsUpdateRequest(BaseModel):
    org_id: str
    weight_price: float = Field(0.30, ge=0.0, le=1.0)
    weight_reliability: float = Field(0.25, ge=0.0, le=1.0)
    weight_lead_time: float = Field(0.15, ge=0.0, le=1.0)
    weight_capacity: float = Field(0.10, ge=0.0, le=1.0)
    weight_quality: float = Field(0.10, ge=0.0, le=1.0)
    weight_logistics: float = Field(0.05, ge=0.0, le=1.0)
    weight_risk: float = Field(0.05, ge=0.0, le=1.0)
    weight_switching_cost: float = Field(0.00, ge=0.0, le=1.0)


class OnboardingSubmissionRequest(BaseModel):
    buyer_org_id: str
    company_name: str
    contact_email: str
    category: str
    location: str
    business_registration_no: Optional[str] = None
    capacity_monthly: float = 50000.0
    moq: float = 1000.0
    lead_time_days: int = 10
    certifications: List[str] = ["ISO-9001", "RoHS"]


class OnboardingReviewRequest(BaseModel):
    reviewer_user_id: Optional[str] = None
    decision: str = Field(..., pattern="^(approved|rejected|suspended)$")
    review_notes: str


# --- Endpoints ---

@router.get("")
async def list_supplier_scorecards(
    buyer_org_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """Returns supplier performance scorecards, health status, and historical trends."""
    profiles_res = await db.execute(select(SupplierProfile).order_by(SupplierProfile.name))
    profiles = profiles_res.scalars().all()

    scorecards = []
    for sp in profiles:
        # Fetch historical records
        records_query = select(SupplierPerformanceRecord).where(
            cast(SupplierPerformanceRecord.supplier_profile_id, String) == str(sp.id)
        )
        if buyer_org_id:
            records_query = records_query.where(cast(SupplierPerformanceRecord.buyer_org_id, String) == str(buyer_org_id))
        
        rec_res = await db.execute(records_query.order_by(desc(SupplierPerformanceRecord.period_label)))
        history = rec_res.scalars().all()

        latest = history[0] if history else None
        otif = latest.otif_rate_percent if latest else (sp.reliability_score * 100.0)
        rejection = latest.quality_rejection_rate_percent if latest else max(0.5, 100.0 - sp.quality_rating)

        health, health_reasons = SupplierScorecardEngine.evaluate_supplier_health(
            otif_rate_percent=otif,
            quality_rejection_rate_percent=rejection,
            financial_stability_score=sp.financial_stability_score,
            has_active_disruption=sp.status == "disrupted",
        )

        scorecards.append({
            "supplier_profile_id": sp.id,
            "name": sp.name,
            "category": sp.category,
            "tier": sp.tier,
            "location": sp.location,
            "reliability_score": sp.reliability_score,
            "quality_rating": sp.quality_rating,
            "financial_stability_score": sp.financial_stability_score,
            "health_status": health,
            "health_reasons": health_reasons,
            "current_metrics": {
                "otif_rate_percent": round(otif, 1),
                "quality_rejection_rate_percent": round(rejection, 1),
                "avg_lead_time_days": latest.avg_lead_time_days if latest else 7.0,
                "avg_delay_days": latest.avg_delay_days if latest else 0.4,
                "fill_rate_percent": latest.fill_rate_percent if latest else 98.2,
                "order_accuracy_percent": latest.order_accuracy_percent if latest else 99.1,
                "response_time_hours": latest.response_time_hours if latest else 3.8,
            },
            "history": [
                {
                    "period_label": h.period_label,
                    "otif_rate_percent": h.otif_rate_percent,
                    "quality_rejection_rate_percent": h.quality_rejection_rate_percent,
                    "avg_lead_time_days": h.avg_lead_time_days,
                    "avg_delay_days": h.avg_delay_days,
                    "health_status": h.health_status,
                }
                for h in history
            ],
        })

    return {"status": "success", "scorecards": scorecards}


@router.get("/weights")
async def get_priority_weights(
    org_id: str = Query(..., description="Buyer Organization UUID"),
    db: AsyncSession = Depends(get_db),
):
    """Retrieves current priority weights for an organization."""
    res = await db.execute(select(PriorityWeights).where(cast(PriorityWeights.org_id, String) == str(org_id)))
    weights = res.scalars().first()
    if not weights:
        return {
            "status": "default",
            "org_id": org_id,
            "weights": {
                "weight_price": 0.30,
                "weight_reliability": 0.25,
                "weight_lead_time": 0.15,
                "weight_capacity": 0.10,
                "weight_quality": 0.10,
                "weight_logistics": 0.05,
                "weight_risk": 0.05,
                "weight_switching_cost": 0.00,
            },
        }
    return {
        "status": "configured",
        "org_id": org_id,
        "weights": {
            "weight_price": weights.weight_price,
            "weight_reliability": weights.weight_reliability,
            "weight_lead_time": weights.weight_lead_time,
            "weight_capacity": weights.weight_capacity,
            "weight_quality": weights.weight_quality,
            "weight_logistics": weights.weight_logistics,
            "weight_risk": weights.weight_risk,
            "weight_switching_cost": weights.weight_switching_cost,
        },
    }


@router.post("/weights")
async def update_priority_weights_and_recalculate(
    payload: PriorityWeightsUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """Updates priority weights and triggers immediate MCDA recalculation across all suppliers."""
    res = await db.execute(select(PriorityWeights).where(cast(PriorityWeights.org_id, String) == str(payload.org_id)))
    record = res.scalars().first()
    if not record:
        record = PriorityWeights(
            id=str(uuid.uuid4()),
            org_id=payload.org_id,
        )
        db.add(record)

    record.weight_price = payload.weight_price
    record.weight_reliability = payload.weight_reliability
    record.weight_lead_time = payload.weight_lead_time
    record.weight_capacity = payload.weight_capacity
    record.weight_quality = payload.weight_quality
    record.weight_logistics = payload.weight_logistics
    record.weight_risk = payload.weight_risk
    record.weight_switching_cost = payload.weight_switching_cost

    # Fetch all components and suppliers to run MCDA recalculation
    comp_res = await db.execute(select(Component).where(cast(Component.organization_id, String) == str(payload.org_id)))
    components = comp_res.scalars().all()

    weight_dict = {
        "weight_price": payload.weight_price,
        "weight_reliability": payload.weight_reliability,
        "weight_lead_time": payload.weight_lead_time,
        "weight_capacity": payload.weight_capacity,
        "weight_quality": payload.weight_quality,
        "weight_logistics": payload.weight_logistics,
        "weight_risk": payload.weight_risk,
        "weight_switching_cost": payload.weight_switching_cost,
    }

    recalculated_per_component = {}

    for comp in components:
        # Get catalog items for this component
        cat_res = await db.execute(
            select(SupplierCatalog, SupplierProfile)
            .join(SupplierProfile, SupplierCatalog.supplier_profile_id == SupplierProfile.id)
            .where(SupplierCatalog.component_id == str(comp.id))
        )
        catalog_rows = cat_res.all()

        supplier_inputs = []
        for cat, prof in catalog_rows:
            # Check existing priority record for switching cost
            prio_res = await db.execute(
                select(SupplierPriority).where(
                    SupplierPriority.buyer_org_id == str(payload.org_id),
                    SupplierPriority.component_id == str(comp.id),
                    SupplierPriority.supplier_profile_id == str(prof.id),
                )
            )
            existing_prio = prio_res.scalars().first()
            sw_cost = existing_prio.switching_cost if existing_prio else 50000.0

            supplier_inputs.append({
                "supplier_profile_id": str(prof.id),
                "name": prof.name,
                "unit_price": cat.unit_price,
                "lead_time_days": cat.lead_time_days,
                "monthly_capacity": cat.monthly_capacity,
                "reliability_score": prof.reliability_score,
                "quality_rating": prof.quality_rating,
                "financial_stability_score": prof.financial_stability_score,
                "logistics_cost": cat.logistics_cost_per_unit,
                "switching_cost": sw_cost,
            })

        # Run deterministic MCDA
        ranked = SupplierScorecardEngine.recalculate_mcda_rankings(supplier_inputs, weight_dict)

        # Update or insert into supplier_priorities
        for item in ranked:
            p_res = await db.execute(
                select(SupplierPriority).where(
                    SupplierPriority.buyer_org_id == str(payload.org_id),
                    SupplierPriority.component_id == str(comp.id),
                    SupplierPriority.supplier_profile_id == str(item["supplier_profile_id"]),
                )
            )
            p_obj = p_res.scalars().first()
            if not p_obj:
                p_obj = SupplierPriority(
                    id=str(uuid.uuid4()),
                    buyer_org_id=str(payload.org_id),
                    component_id=str(comp.id),
                    supplier_profile_id=str(item["supplier_profile_id"]),
                    composite_score=item["composite_score"],
                    price_score=item["score_price"],
                    lead_time_score=item["score_lead_time"],
                    reliability_score=item["score_reliability"],
                    quality_score=item["score_quality"],
                    priority_tier=item["priority_tier"],
                    switching_cost=item["switching_cost"],
                    recommendation_summary=item["priority_reason"],
                    last_evaluated_at=datetime.now(timezone.utc),
                )
                db.add(p_obj)
            else:
                p_obj.composite_score = item["composite_score"]
                p_obj.price_score = item["score_price"]
                p_obj.lead_time_score = item["score_lead_time"]
                p_obj.reliability_score = item["score_reliability"]
                p_obj.quality_score = item["score_quality"]
                p_obj.priority_tier = item["priority_tier"]
                p_obj.recommendation_summary = item["priority_reason"]
                p_obj.last_evaluated_at = datetime.now(timezone.utc)

        recalculated_per_component[comp.name] = ranked

    # Audit log
    audit = AuditEvent(
        id=str(uuid.uuid4()),
        org_id=str(payload.org_id),
        actor="Procurement Lead",
        actor_type="user",
        action="priority_weights_updated",
        entity_type="priority_weights",
        entity_id=str(record.id),
        new_values=weight_dict,
        reason="Buyer reconfigured MCDA decision priorities",
        correlation_id=f"mcda-weights-{record.id}",
    )
    db.add(audit)

    await db.commit()

    return {
        "status": "success",
        "message": "Weights updated and supplier rankings recalculated successfully",
        "weights": weight_dict,
        "rankings_by_component": recalculated_per_component,
    }


@router.get("/concentration")
async def get_concentration_analysis(
    org_id: str = Query(..., description="Buyer Organization UUID"),
    threshold_percent: float = Query(70.0, description="Concentration alert threshold %"),
    db: AsyncSession = Depends(get_db),
):
    """Calculates spend and volume concentration per component to highlight single-source risk."""
    comp_res = await db.execute(select(Component).where(Component.organization_id == org_id))
    components = comp_res.scalars().all()

    analysis = []
    for comp in components:
        # Check active priorities/allocations
        prio_res = await db.execute(
            select(SupplierPriority, SupplierProfile)
            .join(SupplierProfile, SupplierPriority.supplier_profile_id == SupplierProfile.id)
            .where(SupplierPriority.buyer_org_id == org_id, SupplierPriority.component_id == comp.id)
            .order_by(SupplierPriority.priority_tier)
        )
        rows = prio_res.all()

        allocations = []
        for prio, prof in rows:
            # Monthly allocation volume
            vol = (prio.allocation_percent / 100.0) * comp.monthly_demand if prio.allocation_percent else (
                comp.monthly_demand * (0.80 if prio.priority_tier == 1 else (0.20 if prio.priority_tier == 2 else 0.0))
            )
            # Find catalog price
            cat_res = await db.execute(
                select(SupplierCatalog).where(
                    SupplierCatalog.supplier_profile_id == prof.id,
                    SupplierCatalog.component_id == comp.id,
                )
            )
            cat = cat_res.scalars().first()
            unit_price = cat.unit_price if cat else comp.target_unit_price
            spend = vol * unit_price

            allocations.append({
                "supplier_name": prof.name,
                "supplier_profile_id": prof.id,
                "volume": vol,
                "spend": spend,
            })

        conc = SupplierScorecardEngine.calculate_spend_concentration(allocations, threshold_percent)
        analysis.append({
            "component_id": comp.id,
            "component_name": comp.name,
            "category": comp.category,
            "monthly_demand": comp.monthly_demand,
            "concentration": conc,
        })

    return {"status": "success", "components_concentration": analysis}


@router.get("/switching-costs")
async def get_switching_costs(
    component_id: str = Query(..., description="Target Component UUID"),
    db: AsyncSession = Depends(get_db),
):
    """Returns multi-factor switching cost breakdown for alternative suppliers."""
    comp = await db.get(Component, component_id)
    if not comp:
        raise HTTPException(status_code=404, detail="Component not found")

    cat_res = await db.execute(
        select(SupplierCatalog, SupplierProfile)
        .join(SupplierProfile, SupplierCatalog.supplier_profile_id == SupplierProfile.id)
        .where(SupplierCatalog.component_id == component_id)
    )
    rows = cat_res.all()

    alternatives = []
    for cat, prof in rows:
        sw_breakdown = PricingCalculationEngine.calculate_switching_cost(
            qualification_cost=15000.0 if prof.tier != "Tier-1" else 10000.0,
            tooling_cost=20000.0,
            logistics_setup=5000.0 if "India" in prof.location else 15000.0,
            testing_certification=10000.0,
            contract_termination=0.0,
            inventory_transition=5000.0,
        )
        alternatives.append({
            "supplier_name": prof.name,
            "supplier_profile_id": prof.id,
            "tier": prof.tier,
            "unit_price": cat.unit_price,
            "lead_time_days": cat.lead_time_days,
            "switching_cost_breakdown": sw_breakdown,
            "net_economic_impact_summary": (
                f"Switching to {prof.name} incurs ₹{sw_breakdown['total_switching_cost']:,.0f} one-off transition fee, "
                f"amortized at ₹{(sw_breakdown['total_switching_cost']/comp.monthly_demand):.2f}/unit across monthly demand."
            ),
        })

    return {
        "status": "success",
        "component_name": comp.name,
        "alternatives": alternatives,
    }


@router.get("/onboarding")
async def list_onboarding_requests(
    buyer_org_id: str = Query(..., description="Buyer Organization UUID"),
    db: AsyncSession = Depends(get_db),
):
    """Lists supplier onboarding applications and status."""
    res = await db.execute(
        select(SupplierOnboardingRequest)
        .where(SupplierOnboardingRequest.buyer_org_id == buyer_org_id)
        .order_by(desc(SupplierOnboardingRequest.submitted_at))
    )
    requests = res.scalars().all()
    return {"status": "success", "requests": requests}


@router.post("/onboarding")
async def submit_onboarding_request(
    payload: OnboardingSubmissionRequest,
    db: AsyncSession = Depends(get_db),
):
    """Submits a new supplier self-service onboarding request."""
    req = SupplierOnboardingRequest(
        id=str(uuid.uuid4()),
        buyer_org_id=payload.buyer_org_id,
        company_name=payload.company_name,
        contact_email=payload.contact_email,
        category=payload.category,
        location=payload.location,
        business_registration_no=payload.business_registration_no,
        capacity_monthly=payload.capacity_monthly,
        moq=payload.moq,
        lead_time_days=payload.lead_time_days,
        certifications=payload.certifications,
        status="under_review",
        submitted_at=datetime.now(timezone.utc),
    )
    db.add(req)
    await db.commit()
    await db.refresh(req)

    return {"status": "success", "message": "Onboarding request submitted", "request": req}


@router.patch("/onboarding/{request_id}/review")
async def review_onboarding_request(
    request_id: str,
    payload: OnboardingReviewRequest,
    db: AsyncSession = Depends(get_db),
):
    """Approves or rejects a supplier onboarding request."""
    req = await db.get(SupplierOnboardingRequest, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Onboarding request not found")

    req.status = payload.decision
    req.review_notes = payload.review_notes
    req.reviewed_by = payload.reviewer_user_id
    req.reviewed_at = datetime.now(timezone.utc)

    # If approved, register as a SupplierProfile if not already existing
    if payload.decision == "approved":
        existing_res = await db.execute(
            select(SupplierProfile).where(SupplierProfile.name == req.company_name)
        )
        if not existing_res.scalars().first():
            new_profile = SupplierProfile(
                id=str(uuid.uuid4()),
                seller_org_id=req.seller_org_id,
                name=req.company_name,
                category=req.category,
                location=req.location,
                lat=12.9716,
                lng=77.5946,
                tier="Tier-2",
                reliability_score=0.92,
                quality_rating=91.0,
                financial_stability_score=88.0,
                status="active",
                data_provenance="onboarded_vendor",
            )
            db.add(new_profile)

    await db.commit()
    await db.refresh(req)

    return {"status": "success", "message": f"Supplier request {payload.decision}", "request": req}
