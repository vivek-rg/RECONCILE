from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.supplier import (
    SupplierSummarySchema,
    SupplierDigitalProfileSchema,
    ProductAlternativesMapSchema,
    SuppliedProductItemSchema,
)
from app.services.supplier_profile import supplier_profile_service

router = APIRouter()


@router.get("/suppliers", response_model=List[SupplierSummarySchema], tags=["Supplier Digital Profiles"])
async def list_suppliers(
    tier: Optional[str] = Query(None, description="Filter by supplier tier: STRATEGIC, PREFERRED, STANDARD, BACKUP"),
    region: Optional[str] = Query(None, description="Filter by region: NA, APAC, EMEA, LATAM"),
    max_risk: Optional[float] = Query(None, description="Filter suppliers with risk <= max_risk"),
    db: AsyncSession = Depends(get_db),
):
    """List all registered suppliers with operational and risk summaries."""
    return await supplier_profile_service.list_suppliers(db, tier=tier, region=region, max_risk=max_risk)


@router.get("/suppliers/{identifier}", response_model=SupplierDigitalProfileSchema, tags=["Supplier Digital Profiles"])
async def get_supplier_digital_profile(
    identifier: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve full 360-degree Supplier Digital Profile (by supplier code e.g. 'SUP-001' or ID)."""
    profile = await supplier_profile_service.get_supplier_digital_profile(db, identifier)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Supplier '{identifier}' not found in knowledge layer.",
        )
    return profile


@router.get("/suppliers/{identifier}/alternatives", response_model=List[ProductAlternativesMapSchema], tags=["Supplier Digital Profiles"])
async def get_supplier_alternatives(
    identifier: str,
    db: AsyncSession = Depends(get_db),
):
    """Discover qualified alternative suppliers with multi-attribute suitability scores for all products supplied by this vendor."""
    profile = await supplier_profile_service.get_supplier_digital_profile(db, identifier)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Supplier '{identifier}' not found.",
        )
    return profile.alternatives_by_product


@router.get("/suppliers/{identifier}/products", response_model=List[SuppliedProductItemSchema], tags=["Supplier Digital Profiles"])
async def get_supplier_products(
    identifier: str,
    db: AsyncSession = Depends(get_db),
):
    """Get active catalog and price agreements for products supplied by this vendor."""
    profile = await supplier_profile_service.get_supplier_digital_profile(db, identifier)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Supplier '{identifier}' not found.",
        )
    return profile.supplied_products
