"""Dedicated Seller Organization Workspace Routes for RECONCILE Enterprise."""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.models.enterprise import (
    Organization,
    SupplierProfile,
    SupplierCatalogItem,
    Component,
    RFQ,
    RFQRecipient,
    Quotation,
    EnterprisePurchaseOrder,
)
from app.api.routes_auth import get_current_user, EnterpriseUser

router = APIRouter(prefix="/seller", tags=["Seller Organization Workspace"])


class UpdateCatalogItemRequest(BaseModel):
    unit_price: Optional[float] = None
    monthly_capacity: Optional[float] = None
    lead_time_days: Optional[int] = None
    min_order_qty: Optional[float] = None
    floor_margin_percent: Optional[float] = None


@router.get("/overview")
def get_seller_overview(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Aggregate seller metrics: total revenue, active RFQs, active POs, capacity utilization."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "seller":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Seller workspace is restricted to authorized seller organizations",
        )

    supp_profile = db.query(SupplierProfile).filter(SupplierProfile.seller_org_id == org.id).first()
    supp_id = supp_profile.id if supp_profile else None

    # Calculate metrics
    pos = db.query(EnterprisePurchaseOrder).filter(EnterprisePurchaseOrder.seller_org_id == org.id).all()
    total_revenue = sum(p.total_amount for p in pos)
    active_orders_count = sum(1 for p in pos if p.status in ["approved", "in_transit", "acknowledged"])

    # Active RFQs targeting this seller
    recips = db.query(RFQRecipient).filter(RFQRecipient.seller_org_id == org.id).all()
    rfq_count = len(recips)

    # Quotations submitted
    quotes = db.query(Quotation).filter(Quotation.seller_org_id == org.id).all()

    # Catalog capacity
    catalog_items = (
        db.query(SupplierCatalogItem)
        .filter(SupplierCatalogItem.supplier_profile_id == supp_id)
        .all()
        if supp_id
        else []
    )
    total_capacity = sum(item.monthly_capacity for item in catalog_items)
    allocated_volume = sum(p.quantity for p in pos if p.status in ["approved", "in_transit"])
    capacity_utilization = round((allocated_volume / max(1.0, total_capacity)) * 100.0, 1)

    return {
        "seller_organization": org.name,
        "seller_slug": org.slug,
        "supplier_name": supp_profile.name if supp_profile else org.name,
        "reliability_rating": float(supp_profile.reliability_score if supp_profile else 0.96) * 100.0,
        "total_revenue": total_revenue,
        "active_orders_count": active_orders_count,
        "pending_rfqs_count": rfq_count,
        "total_quotations_submitted": len(quotes),
        "total_monthly_capacity": total_capacity,
        "capacity_utilization_pct": min(100.0, capacity_utilization),
    }


@router.get("/catalog")
def get_seller_catalog(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Retrieve seller's own product catalog with private costs and margin limits."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "seller":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Private seller catalog is restricted to authorized seller organizations",
        )

    supp_profile = db.query(SupplierProfile).filter(SupplierProfile.seller_org_id == org.id).first()
    if not supp_profile:
        return []

    items = db.query(SupplierCatalogItem).filter(SupplierCatalogItem.supplier_profile_id == supp_profile.id).all()
    results = []
    for item in items:
        comp = db.query(Component).filter(Component.id == item.component_id).first()
        results.append({
            "id": str(item.id),
            "component_id": str(item.component_id),
            "component_name": comp.name if comp else "Component",
            "component_category": comp.category if comp else "",
            "sku": comp.sku if comp else "",
            "unit_price": item.unit_price,
            "currency": item.currency,
            "lead_time_days": item.lead_time_days,
            "min_order_qty": item.min_order_qty,
            "monthly_capacity": item.monthly_capacity,
            "internal_unit_cost": item.internal_unit_cost,  # Protected: only visible to seller
            "floor_margin_percent": item.floor_margin_percent,
            "payment_terms": item.payment_terms,
            "quality_grade": item.quality_grade,
            "is_active": item.is_active,
        })
    return results


@router.get("/orders")
def get_seller_orders(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Retrieve Purchase Orders awarded to this seller."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "seller":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Seller purchase orders are restricted to authorized seller organizations",
        )

    orders = (
        db.query(EnterprisePurchaseOrder)
        .filter(EnterprisePurchaseOrder.seller_org_id == org.id)
        .order_by(EnterprisePurchaseOrder.created_at.desc())
        .all()
    )

    results = []
    for o in orders:
        comp = db.query(Component).filter(Component.id == o.component_id).first()
        results.append({
            "id": str(o.id),
            "po_number": o.po_number,
            "component_name": comp.name if comp else "Component",
            "quantity": o.quantity,
            "unit_price": o.unit_price,
            "total_amount": o.total_amount,
            "currency": o.currency,
            "lead_time_days": o.lead_time_days,
            "delivery_date": o.delivery_date.isoformat(),
            "status": o.status,
            "approval_status": o.approval_status,
            "created_at": o.created_at.isoformat(),
        })
    return results


@router.put("/catalog/{item_id}")
def update_seller_catalog_item(
    item_id: str,
    req: UpdateCatalogItemRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Update private catalog item parameters with strict seller ownership verification."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "seller":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Only seller organizations may update catalog parameters",
        )

    supp_profile = db.query(SupplierProfile).filter(SupplierProfile.seller_org_id == org.id).first()
    if not supp_profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier profile not found")

    item = db.query(SupplierCatalogItem).filter(SupplierCatalogItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Catalog item not found")

    # Strict ownership verification: Seller A cannot update Seller B's catalog item
    if item.supplier_profile_id != supp_profile.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to modify another supplier's catalog item",
        )

    if req.unit_price is not None:
        item.unit_price = req.unit_price
    if req.monthly_capacity is not None:
        item.monthly_capacity = req.monthly_capacity
    if req.lead_time_days is not None:
        item.lead_time_days = req.lead_time_days
    if req.min_order_qty is not None:
        item.min_order_qty = req.min_order_qty
    if req.floor_margin_percent is not None:
        item.floor_margin_percent = req.floor_margin_percent

    db.commit()
    db.refresh(item)
    return {
        "success": True,
        "message": "Catalog item updated successfully",
        "item_id": str(item.id),
        "unit_price": item.unit_price,
        "floor_margin_percent": item.floor_margin_percent,
    }
