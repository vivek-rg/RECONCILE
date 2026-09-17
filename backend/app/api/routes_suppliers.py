"""FastAPI routes for Supplier and Product directory."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_async_db
from app.models.supplier import Supplier, SupplierProduct
from app.models.product import Product
from app.schemas.supplier import SupplierResponse, SupplierDetailResponse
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
    query = select(Supplier)
    if provenance:
        query = query.where(Supplier.data_provenance == provenance)
    if category:
        query = query.where(Supplier.category == category)
    if status:
        query = query.where(Supplier.status == status)

    result = await db.execute(query)
    suppliers = result.scalars().all()
    return suppliers


@router.get("/suppliers/{supplier_id}", response_model=SupplierDetailResponse)
async def get_supplier_detail(
    supplier_id: str,
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve full supplier 360-degree digital profile including products and contracts."""
    query = (
        select(Supplier)
        .options(selectinload(Supplier.supplier_products), selectinload(Supplier.contracts))
        .where(Supplier.id == supplier_id)
    )
    result = await db.execute(query)
    supplier = result.scalars().first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return supplier


@router.get("/products", response_model=List[ProductResponse])
async def list_products(
    category: Optional[str] = Query(None, description="Filter by category"),
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve all normalized master products/SKUs."""
    query = select(Product)
    if category:
        query = query.where(Product.category == category)
    result = await db.execute(query)
    products = result.scalars().all()
    return products
