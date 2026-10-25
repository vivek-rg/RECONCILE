"""FastAPI routes for Supplier and Product directory."""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_async_db
from app.models.enterprise import SupplierProfile, SupplierCatalogItem, Component
from app.schemas.supplier import SupplierResponse, SupplierDetailResponse, SupplierProductResponse
from app.schemas.product import ProductResponse

router = APIRouter()


@router.get("/suppliers", response_model=List[SupplierResponse])
async def list_suppliers(
    provenance: Optional[str] = Query(None, description="Filter by data provenance (e.g. real_pilot, synthetic)"),
    category: Optional[str] = Query(None, description="Filter by category"),
    status: Optional[str] = Query(None, description="Filter by status"),
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve all suppliers with optional provenance and category filters."""
    query = select(SupplierProfile)
    if provenance:
        query = query.where(SupplierProfile.data_provenance == provenance)
    if category:
        query = query.where(SupplierProfile.category == category)
    if status:
        query = query.where(SupplierProfile.status == status)

    result = await db.execute(query)
    suppliers = result.scalars().all()
    return [
        SupplierResponse(
            id=str(s.id),
            name=s.name,
            category=s.category,
            location=s.location,
            lat=s.lat,
            lng=s.lng,
            capacity=100000.0,
            status=s.status,
            reliability_score=s.reliability_score,
            data_provenance=s.data_provenance,
            created_at=s.created_at,
            updated_at=s.updated_at,
        )
        for s in suppliers
    ]


@router.get("/suppliers/{supplier_id}", response_model=SupplierDetailResponse)
async def get_supplier_detail(
    supplier_id: str,
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve full supplier 360-degree digital profile including catalog products and contracts."""
    query = select(SupplierProfile).where(SupplierProfile.id == supplier_id)
    result = await db.execute(query)
    supplier = result.scalars().first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    cat_res = await db.execute(
        select(SupplierCatalogItem).where(SupplierCatalogItem.supplier_profile_id == supplier.id)
    )
    cat_items = cat_res.scalars().all()
    supplier_products = [
        SupplierProductResponse(
            id=str(c.id),
            supplier_id=str(supplier.id),
            product_id=str(c.component_id),
            price=c.unit_price,
            lead_time_days=c.lead_time_days,
            capacity=c.monthly_capacity,
            min_order_qty=c.min_order_qty,
            data_provenance=supplier.data_provenance,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in cat_items
    ]

    return SupplierDetailResponse(
        id=str(supplier.id),
        name=supplier.name,
        category=supplier.category,
        location=supplier.location,
        lat=supplier.lat,
        lng=supplier.lng,
        capacity=100000.0,
        status=supplier.status,
        reliability_score=supplier.reliability_score,
        data_provenance=supplier.data_provenance,
        created_at=supplier.created_at,
        updated_at=supplier.updated_at,
        supplier_products=supplier_products,
        contracts=[],
    )


@router.get("/products", response_model=List[ProductResponse])
async def list_products(
    category: Optional[str] = Query(None, description="Filter by category"),
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve all normalized master components/SKUs."""
    query = select(Component)
    if category:
        query = query.where(Component.category == category)
    result = await db.execute(query)
    components = result.scalars().all()
    return [
        ProductResponse(
            id=str(c.id),
            name=c.name,
            category=c.category,
            unit_of_measure=c.unit_of_measure,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in components
    ]


class RecordOutcomeRequest(BaseModel):
    po_id: str
    delivered_on_time: bool = True
    delivered_at_quoted_price: bool = True
    quality_passed: bool = True
    actor: str = "RECEIVING_INSPECTION"


@router.post("/suppliers/outcomes")
async def record_delivery_outcome(
    payload: RecordOutcomeRequest,
    db: AsyncSession = Depends(get_async_db),
):
    """Record actual PO delivery outcome and update supplier reliability score via feedback loop."""
    from app.db.session import SessionLocal
    from app.feedback.feedback_loop import record_order_delivery_outcome

    sync_db = SessionLocal()
    try:
        outcome = record_order_delivery_outcome(
            po_id=payload.po_id,
            delivered_on_time=payload.delivered_on_time,
            delivered_at_quoted_price=payload.delivered_at_quoted_price,
            quality_passed=payload.quality_passed,
            db=sync_db,
            actor=payload.actor
        )
        return outcome
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        sync_db.close()

