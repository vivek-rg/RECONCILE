"""Enterprise Quotation Management, Manual Updates, and Versioning Router.

Provides deterministic commercial calculations, tiered volume pricing,
and quotation version history with side-by-side diffing.
"""

from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.db.session import get_db
from app.models.enterprise import Quotation, QuotationVersion, AuditEvent, RFQ
from app.services.pricing_calculation_engine import PricingCalculationEngine


router = APIRouter(prefix="/quotations", tags=["Quotation Management"])


# --- Schemas ---

class VolumeTierInput(BaseModel):
    min_quantity: float
    max_quantity: Optional[float] = None
    unit_price: float
    discount_percent: float = 0.0


class ManualQuotationUpdateRequest(BaseModel):
    user_id: Optional[str] = None
    user_name: Optional[str] = "Procurement Specialist"
    unit_price: float
    available_quantity: Optional[float] = None
    lead_time_days: Optional[int] = None
    min_order_qty: Optional[float] = None
    logistics_cost: Optional[float] = 0.0
    packaging_cost: Optional[float] = 0.0
    tax_rate_percent: Optional[float] = 18.0
    discount_percent: Optional[float] = 0.0
    payment_terms: Optional[str] = "Net 30"
    delivery_terms: Optional[str] = "FOB Origin"
    validity_days: Optional[int] = 30
    warranty_months: Optional[int] = 12
    volume_tiers: Optional[List[VolumeTierInput]] = None
    notes: Optional[str] = None
    change_reason: str = Field(..., description="Mandatory audit explanation for manual price or terms adjustment")


class LandedCostCalcRequest(BaseModel):
    quantity: float
    base_unit_price: float
    volume_tiers: Optional[List[VolumeTierInput]] = None
    discount_percent: float = 0.0
    fixed_discount: float = 0.0
    early_payment_discount_percent: float = 0.0
    logistics_per_unit: float = 0.0
    logistics_fixed: float = 0.0
    packaging_per_unit: float = 0.0
    insurance_per_unit: float = 0.0
    tax_rate_percent: float = 18.0
    currency: str = "INR"


# --- Endpoints ---

@router.post("/calculate-landed-cost")
async def calculate_landed_cost(payload: LandedCostCalcRequest):
    """Deterministic pricing endpoint for real-time landed cost previews."""
    tiers_dict = [t.model_dump() for t in payload.volume_tiers] if payload.volume_tiers else []
    breakdown = PricingCalculationEngine.calculate_landed_cost(
        quantity=payload.quantity,
        base_unit_price=payload.base_unit_price,
        volume_tiers=tiers_dict,
        discount_percent=payload.discount_percent,
        fixed_discount=payload.fixed_discount,
        early_payment_discount_percent=payload.early_payment_discount_percent,
        logistics_per_unit=payload.logistics_per_unit,
        logistics_fixed=payload.logistics_fixed,
        packaging_per_unit=payload.packaging_per_unit,
        insurance_per_unit=payload.insurance_per_unit,
        tax_rate_percent=payload.tax_rate_percent,
        currency=payload.currency,
    )
    return {
        "status": "success",
        "breakdown": breakdown.__dict__,
    }


@router.post("/{quotation_id}/update-manual")
async def update_quotation_manually(
    quotation_id: str,
    payload: ManualQuotationUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """Manually update quotation parameters, archive current version, and record audit log."""
    quote = await db.get(Quotation, quotation_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quotation not found")

    # 1. Fetch parent RFQ to know target quantity
    rfq = await db.get(RFQ, quote.rfq_id)
    eval_qty = rfq.target_quantity if rfq else quote.available_quantity

    # 2. Archive current quotation state into QuotationVersion
    old_version_num = quote.version_number or 1
    
    # Calculate old landed unit cost
    old_breakdown = PricingCalculationEngine.calculate_landed_cost(
        quantity=eval_qty,
        base_unit_price=quote.unit_price,
        volume_tiers=quote.volume_tiers_json or [],
        discount_percent=quote.discount_percent or 0.0,
        logistics_per_unit=quote.logistics_cost or 0.0,
        packaging_per_unit=quote.packaging_cost or 0.0,
        tax_rate_percent=quote.tax_rate_percent or 18.0,
    )

    version_record = QuotationVersion(
        id=str(uuid.uuid4()),
        quotation_id=quote.id,
        version_number=old_version_num,
        unit_price=quote.unit_price,
        total_price=quote.total_price,
        landed_unit_cost=old_breakdown.effective_landed_unit_cost,
        volume_tiers_json=quote.volume_tiers_json or [],
        logistics_cost=quote.logistics_cost or 0.0,
        packaging_cost=quote.packaging_cost or 0.0,
        tax_rate_percent=quote.tax_rate_percent or 18.0,
        payment_terms=quote.payment_terms or "Net 30",
        delivery_terms=quote.delivery_terms or "FOB Origin",
        validity_days=quote.validity_days or 30,
        lead_time_days=quote.lead_time_days or 7,
        min_order_qty=quote.min_order_qty or 1000.0,
        change_reason=payload.change_reason,
        changed_by_user_id=payload.user_id,
        changed_by_name=payload.user_name or "Seller Rep",
    )
    db.add(version_record)

    # 3. Apply updates to the active Quotation
    tiers_dict = [t.model_dump() for t in payload.volume_tiers] if payload.volume_tiers else (quote.volume_tiers_json or [])
    new_version_num = old_version_num + 1

    quote.unit_price = payload.unit_price
    if payload.available_quantity is not None:
        quote.available_quantity = payload.available_quantity
    if payload.lead_time_days is not None:
        quote.lead_time_days = payload.lead_time_days
    if payload.min_order_qty is not None:
        quote.min_order_qty = payload.min_order_qty
    if payload.logistics_cost is not None:
        quote.logistics_cost = payload.logistics_cost
    if payload.packaging_cost is not None:
        quote.packaging_cost = payload.packaging_cost
    if payload.tax_rate_percent is not None:
        quote.tax_rate_percent = payload.tax_rate_percent
    if payload.discount_percent is not None:
        quote.discount_percent = payload.discount_percent
    if payload.payment_terms:
        quote.payment_terms = payload.payment_terms
    if payload.delivery_terms:
        quote.delivery_terms = payload.delivery_terms
    if payload.validity_days is not None:
        quote.validity_days = payload.validity_days
    if payload.warranty_months is not None:
        quote.warranty_months = payload.warranty_months
    if payload.notes is not None:
        quote.notes = payload.notes

    quote.volume_tiers_json = tiers_dict
    quote.version_number = new_version_num
    quote.updated_by_user_id = payload.user_id

    # 4. Deterministic Recalculation
    new_breakdown = PricingCalculationEngine.calculate_landed_cost(
        quantity=eval_qty,
        base_unit_price=quote.unit_price,
        volume_tiers=tiers_dict,
        discount_percent=quote.discount_percent,
        logistics_per_unit=quote.logistics_cost,
        packaging_per_unit=quote.packaging_cost,
        tax_rate_percent=quote.tax_rate_percent,
    )
    quote.total_price = new_breakdown.total_landed_cost
    quote.breakdown_json = new_breakdown.__dict__

    # 5. Create Audit Event
    audit = AuditEvent(
        id=str(uuid.uuid4()),
        org_id=quote.seller_org_id,
        actor=payload.user_name or "Seller Rep",
        actor_type="user",
        action="quotation_manual_update",
        entity_type="quotation",
        entity_id=quote.id,
        old_values={
            "version": old_version_num,
            "unit_price": version_record.unit_price,
            "lead_time": version_record.lead_time_days,
            "landed_unit_cost": version_record.landed_unit_cost,
        },
        new_values={
            "version": new_version_num,
            "unit_price": quote.unit_price,
            "lead_time": quote.lead_time_days,
            "landed_unit_cost": new_breakdown.effective_landed_unit_cost,
        },
        reason=payload.change_reason,
        correlation_id=f"quote-ver-{new_version_num}-{quote.quote_number}",
    )
    db.add(audit)

    await db.commit()
    await db.refresh(quote)

    return {
        "status": "success",
        "message": f"Quotation {quote.quote_number} updated to version {quote.version_number}",
        "quotation": {
            "id": quote.id,
            "quote_number": quote.quote_number,
            "version_number": quote.version_number,
            "unit_price": quote.unit_price,
            "total_price": quote.total_price,
            "lead_time_days": quote.lead_time_days,
            "effective_landed_unit_cost": new_breakdown.effective_landed_unit_cost,
            "breakdown": quote.breakdown_json,
        },
    }


@router.get("/{quotation_id}/versions")
async def get_quotation_version_history(
    quotation_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Returns complete version history with diffs against current active quote."""
    quote = await db.get(Quotation, quotation_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quotation not found")

    res = await db.execute(
        select(QuotationVersion)
        .where(QuotationVersion.quotation_id == quotation_id)
        .order_by(desc(QuotationVersion.version_number))
    )
    historical_versions = res.scalars().all()

    # Build active current version object
    current_version = {
        "version_number": quote.version_number or 1,
        "is_current": True,
        "unit_price": quote.unit_price,
        "total_price": quote.total_price,
        "landed_unit_cost": quote.breakdown_json.get("effective_landed_unit_cost", quote.unit_price) if quote.breakdown_json else quote.unit_price,
        "lead_time_days": quote.lead_time_days,
        "min_order_qty": quote.min_order_qty,
        "logistics_cost": quote.logistics_cost,
        "packaging_cost": quote.packaging_cost,
        "tax_rate_percent": quote.tax_rate_percent,
        "payment_terms": quote.payment_terms,
        "delivery_terms": quote.delivery_terms,
        "volume_tiers": quote.volume_tiers_json or [],
        "changed_by": "Current Active",
        "change_reason": "Latest commercial terms",
        "created_at": quote.updated_at.isoformat() if quote.updated_at else datetime.now(timezone.utc).isoformat(),
    }

    history_list = []
    for hv in historical_versions:
        history_list.append({
            "id": hv.id,
            "version_number": hv.version_number,
            "is_current": False,
            "unit_price": hv.unit_price,
            "total_price": hv.total_price,
            "landed_unit_cost": hv.landed_unit_cost,
            "lead_time_days": hv.lead_time_days,
            "min_order_qty": hv.min_order_qty,
            "logistics_cost": hv.logistics_cost,
            "packaging_cost": hv.packaging_cost,
            "tax_rate_percent": hv.tax_rate_percent,
            "payment_terms": hv.payment_terms,
            "delivery_terms": hv.delivery_terms,
            "volume_tiers": hv.volume_tiers_json or [],
            "changed_by": hv.changed_by_name or "Seller Rep",
            "change_reason": hv.change_reason or "Revision adjustment",
            "created_at": hv.created_at.isoformat() if hv.created_at else None,
        })

    all_versions = [current_version] + history_list

    return {
        "status": "success",
        "quotation_id": quote.id,
        "quote_number": quote.quote_number,
        "current_version_number": quote.version_number or 1,
        "versions": all_versions,
    }
