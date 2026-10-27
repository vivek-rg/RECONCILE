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

    # Query legacy suppliers
    from app.models.supplier import Supplier, SupplierProduct as LegacySP, Contract as LegacyContract
    legacy_query = select(Supplier)
    if provenance:
        legacy_query = legacy_query.where(Supplier.data_provenance == provenance)
    if category:
        legacy_query = legacy_query.where(Supplier.category == category)
    if status:
        legacy_query = legacy_query.where(Supplier.status == status)

    legacy_res = await db.execute(legacy_query)
    legacy_suppliers = legacy_res.scalars().all()

    profile_items = [
        SupplierResponse(
            id=s.id,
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
    legacy_items = [
        SupplierResponse(
            id=s.id,
            name=s.name,
            category=s.category,
            location=s.location,
            lat=s.lat,
            lng=s.lng,
            capacity=s.capacity,
            status=s.status,
            reliability_score=s.reliability_score,
            data_provenance=s.data_provenance,
            created_at=s.created_at,
            updated_at=s.updated_at,
        )
        for s in legacy_suppliers
    ]
    return profile_items + legacy_items


@router.get("/suppliers/{supplier_id}", response_model=SupplierDetailResponse)
async def get_supplier_detail(
    supplier_id: str,
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve full supplier 360-degree digital profile including catalog products and contracts."""
    query = select(SupplierProfile).where(SupplierProfile.id == supplier_id)
    result = await db.execute(query)
    supplier = result.scalars().first()
    if supplier:
        cat_res = await db.execute(
            select(SupplierCatalogItem).where(SupplierCatalogItem.supplier_profile_id == supplier.id)
        )
        cat_items = cat_res.scalars().all()
        supplier_products = [
            SupplierProductResponse(
                id=c.id,
                supplier_id=supplier.id,
                product_id=c.component_id,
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
            id=supplier.id,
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

    # Check legacy suppliers
    from app.models.supplier import Supplier, SupplierProduct as LegacySP, Contract as LegacyContract
    l_res = await db.execute(
        select(Supplier)
        .options(selectinload(Supplier.supplier_products), selectinload(Supplier.contracts))
        .where(Supplier.id == supplier_id)
    )
    legacy_supp = l_res.scalars().first()
    if not legacy_supp:
        raise HTTPException(status_code=404, detail="Supplier not found")

    legacy_products = [
        SupplierProductResponse(
            id=sp.id,
            supplier_id=legacy_supp.id,
            product_id=sp.product_id,
            price=sp.price,
            lead_time_days=sp.lead_time_days,
            capacity=sp.capacity,
            min_order_qty=sp.min_order_qty,
            data_provenance=sp.data_provenance,
            created_at=sp.created_at,
            updated_at=sp.updated_at,
        )
        for sp in (legacy_supp.supplier_products or [])
    ]
    from app.schemas.supplier import ContractResponse
    legacy_contracts = [
        ContractResponse(
            id=ct.id,
            supplier_id=legacy_supp.id,
            min_order_qty=ct.min_order_qty,
            max_order_qty=ct.max_order_qty,
            exclusivity_terms=ct.exclusivity_terms,
            valid_until=ct.valid_until,
            data_provenance=ct.data_provenance,
            created_at=ct.created_at,
            updated_at=ct.updated_at,
        )
        for ct in (legacy_supp.contracts or [])
    ]

    return SupplierDetailResponse(
        id=legacy_supp.id,
        name=legacy_supp.name,
        category=legacy_supp.category,
        location=legacy_supp.location,
        lat=legacy_supp.lat,
        lng=legacy_supp.lng,
        capacity=legacy_supp.capacity,
        status=legacy_supp.status,
        reliability_score=legacy_supp.reliability_score,
        data_provenance=legacy_supp.data_provenance,
        created_at=legacy_supp.created_at,
        updated_at=legacy_supp.updated_at,
        supplier_products=legacy_products,
        contracts=legacy_contracts,
    )


@router.get("/products", response_model=List[ProductResponse])
async def list_products(
    category: Optional[str] = Query(None, description="Filter by category"),
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve all normalized master components/SKUs (enterprise and legacy)."""
    query = select(Component)
    if category:
        query = query.where(Component.category == category)
    result = await db.execute(query)
    components = result.scalars().all()

    from app.models.product import Product
    prod_query = select(Product)
    if category:
        prod_query = prod_query.where(Product.category == category)
    prod_res = await db.execute(prod_query)
    legacy_products = prod_res.scalars().all()

    all_products = [
        ProductResponse(
            id=c.id,
            name=c.name,
            category=c.category,
            unit_of_measure=c.unit_of_measure,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in components
    ] + [
        ProductResponse(
            id=p.id,
            name=p.name,
            category=p.category,
            unit_of_measure=p.unit_of_measure,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in legacy_products
    ]
    return all_products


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

