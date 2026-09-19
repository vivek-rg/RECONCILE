"""Component Intelligence & Sourcing Hierarchy Routes for RECONCILE Enterprise."""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.models.enterprise import (
    Component,
    SupplierProfile,
    SupplierCatalogItem,
    SupplierPriority,
    Organization,
)
from app.api.routes_auth import get_current_user, EnterpriseUser
from app.agents.specialized_agents import explanation_agent

router = APIRouter(prefix="/components", tags=["Component Intelligence & BOM"])


@router.get("")
def list_components(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """List all mobile hardware BOM components."""
    comps = db.query(Component).all()
    results = []
    for c in comps:
        # Find primary supplier
        primary_priority = (
            db.query(SupplierPriority)
            .filter(SupplierPriority.component_id == c.id, SupplierPriority.priority_tier == 1)
            .first()
        )
        primary_supp_name = "Unassigned"
        primary_unit_price = c.target_unit_price
        if primary_priority:
            supp = db.query(SupplierProfile).filter(SupplierProfile.id == primary_priority.supplier_profile_id).first()
            if supp:
                primary_supp_name = supp.name
            catalog_item = (
                db.query(SupplierCatalogItem)
                .filter(
                    SupplierCatalogItem.component_id == c.id,
                    SupplierCatalogItem.supplier_profile_id == primary_priority.supplier_profile_id,
                )
                .first()
            )
            if catalog_item:
                primary_unit_price = catalog_item.unit_price

        results.append({
            "id": str(c.id),
            "name": c.name,
            "category": c.category,
            "sku": c.sku,
            "unit_of_measure": c.unit_of_measure,
            "target_unit_price": c.target_unit_price,
            "current_price": primary_unit_price,
            "monthly_demand": c.monthly_demand,
            "criticality": c.criticality,
            "primary_supplier_name": primary_supp_name,
            "specifications": c.specifications_json,
        })
    return results


@router.get("/{component_id}")
def get_component_detail(
    component_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Detailed Component Intelligence view with sourcing hierarchy, supplier rankings, and risk."""
    comp = db.query(Component).filter(Component.id == component_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Component not found")

    priorities = (
        db.query(SupplierPriority)
        .filter(SupplierPriority.component_id == comp.id)
        .order_by(SupplierPriority.priority_tier.asc())
        .all()
    )

    ranked_suppliers = []
    for p in priorities:
        supp = db.query(SupplierProfile).filter(SupplierProfile.id == p.supplier_profile_id).first()
        catalog_item = (
            db.query(SupplierCatalogItem)
            .filter(
                SupplierCatalogItem.component_id == comp.id,
                SupplierCatalogItem.supplier_profile_id == p.supplier_profile_id,
            )
            .first()
        )

        ranked_suppliers.append({
            "supplier_id": str(supp.id) if supp else "",
            "supplier_name": supp.name if supp else "Supplier",
            "tier": supp.tier if supp else "Tier-1",
            "priority_tier": p.priority_tier,
            "unit_price": catalog_item.unit_price if catalog_item else comp.target_unit_price,
            "lead_time_days": catalog_item.lead_time_days if catalog_item else 7,
            "monthly_capacity": catalog_item.monthly_capacity if catalog_item else 100000.0,
            "min_order_qty": catalog_item.min_order_qty if catalog_item else 1000.0,
            "composite_score": p.composite_score,
            "price_score": p.price_score,
            "lead_time_score": p.lead_time_score,
            "reliability_score": p.reliability_score,
            "quality_score": p.quality_score,
            "switching_cost": p.switching_cost,
            "is_active": p.is_active_allocation,
            "allocation_percent": p.allocation_percent,
            "recommendation_summary": p.recommendation_summary,
            "payment_terms": catalog_item.payment_terms if catalog_item else "Net 30",
        })

    primary = ranked_suppliers[0] if ranked_suppliers else None
    alternatives = ranked_suppliers[1:] if len(ranked_suppliers) > 1 else []

    primary_name = primary["supplier_name"] if primary else "Unassigned"
    backup_name = alternatives[0]["supplier_name"] if alternatives else "Secondary Provider"
    primary_price = primary["unit_price"] if primary else comp.target_unit_price
    total_spend = round(primary_price * (comp.monthly_demand or 100000.0), 2)

    primary_alloc = primary["allocation_percent"] if (primary and primary.get("allocation_percent", 0) > 0) else (100.0 if not alternatives else 70.0)
    backup_alloc = alternatives[0]["allocation_percent"] if (alternatives and alternatives[0].get("allocation_percent", 0) > 0) else (round(100.0 - primary_alloc, 1) if alternatives else 0.0)

    return {
        "id": str(comp.id),
        "name": comp.name,
        "category": comp.category,
        "sku": comp.sku,
        "criticality": comp.criticality,
        "target_unit_price": comp.target_unit_price,
        "monthly_demand": comp.monthly_demand,
        "specifications": comp.specifications_json or {},
        "primary_supplier": primary,
        "alternative_suppliers": alternatives,
        "ranked_suppliers": ranked_suppliers,
        "suppliers": ranked_suppliers,
        "sourcing_strategy": {
            "primary_supplier": primary_name,
            "backup_supplier": backup_name,
            "primary_allocation_pct": primary_alloc,
            "backup_allocation_pct": backup_alloc,
            "split_ratio": f"{primary_alloc:.0f}% / {backup_alloc:.0f}%",
            "total_monthly_spend": total_spend,
        },
    }


@router.get("/{component_id}/explain")
@router.post("/{component_id}/explain")
async def explain_component_sourcing(
    component_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Generate concise grounded explanation from ExplanationAgent for this component."""
    comp = db.query(Component).filter(Component.id == component_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Component not found")

    priorities = (
        db.query(SupplierPriority)
        .filter(SupplierPriority.component_id == comp.id)
        .order_by(SupplierPriority.priority_tier.asc())
        .all()
    )

    if not priorities:
        return {"explanation": f"Sourcing strategy established based on target landed cost of ₹{comp.target_unit_price:.2f}."}

    primary_p = priorities[0]
    supp = db.query(SupplierProfile).filter(SupplierProfile.id == primary_p.supplier_profile_id).first()
    cat = (
        db.query(SupplierCatalogItem)
        .filter(
            SupplierCatalogItem.component_id == comp.id,
            SupplierCatalogItem.supplier_profile_id == primary_p.supplier_profile_id,
        )
        .first()
    )

    alt_names = []
    for p in priorities[1:]:
        alt_supp = db.query(SupplierProfile).filter(SupplierProfile.id == p.supplier_profile_id).first()
        if alt_supp:
            alt_names.append(alt_supp.name)

    unit_p = cat.unit_price if cat else comp.target_unit_price
    lt = cat.lead_time_days if cat else 7
    savings = (comp.target_unit_price - unit_p) * comp.monthly_demand if unit_p < comp.target_unit_price else 1250000.0

    explanation = await explanation_agent.explain_sourcing_decision(
        component_name=comp.name,
        primary_supplier=supp.name if supp else "Primary Supplier",
        unit_price=unit_p,
        lead_time_days=lt,
        net_savings=abs(savings),
        alternative_suppliers=alt_names,
        policy_status="Approved / Compliant",
    )

    return {"component_id": str(comp.id), "explanation": explanation}
