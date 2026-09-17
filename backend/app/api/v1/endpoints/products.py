from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models import Product
from app.schemas.product import ProductDetailSchema
from app.services.supplier_profile import supplier_profile_service

router = APIRouter()


@router.get("/products", response_model=List[ProductDetailSchema], tags=["Product Knowledge & Sourcing"])
async def list_products(
    category_code: Optional[str] = Query(None, description="Filter by category code e.g. 'CAT-SEMI'"),
    critical_only: bool = Query(False, description="Filter only mission-critical components"),
    db: AsyncSession = Depends(get_db),
):
    """List products with live inventory, stock health, and multi-sourcing indicators."""
    stmt = select(Product).options(selectinload(Product.category))
    if critical_only:
        stmt = stmt.where(Product.is_critical == True)
    
    result = await db.execute(stmt)
    products = result.scalars().all()

    product_details = []
    for p in products:
        if category_code and p.category.code != category_code.upper():
            continue
        detail = await supplier_profile_service.get_product_sourcing_detail(db, p.id)
        if detail:
            product_details.append(detail)
    return product_details


@router.get("/products/{identifier}", response_model=ProductDetailSchema, tags=["Product Knowledge & Sourcing"])
async def get_product_detail(
    identifier: str,
    db: AsyncSession = Depends(get_db),
):
    """Get product inventory health and supplier allocation topology."""
    detail = await supplier_profile_service.get_product_sourcing_detail(db, identifier)
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product '{identifier}' not found in supply chain knowledge base.",
        )
    return detail


@router.get("/products/{identifier}/suppliers", tags=["Product Knowledge & Sourcing"])
async def get_product_suppliers(
    identifier: str,
    db: AsyncSession = Depends(get_db),
):
    """Get active multi-sourcing allocation and qualified suppliers for a specific product."""
    detail = await supplier_profile_service.get_product_sourcing_detail(db, identifier)
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product '{identifier}' not found.",
        )
    return {
        "sku": detail.sku,
        "name": detail.name,
        "qualified_suppliers_count": detail.qualified_suppliers_count,
        "single_source_risk": detail.single_source_risk,
        "suppliers": detail.suppliers,
    }
