"""Unit tests for Phase 1 Data Models & Relationships"""
import pytest
from datetime import date
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models import (
    Supplier,
    SupplierProfile,
    SupplierTier,
    SupplierStatus,
    ProductCategory,
    Product,
    SupplierPrice,
    PurchaseOrder,
    PurchaseOrderItem,
    Inventory,
    Policy,
    PolicyType,
)


@pytest.mark.asyncio
async def test_supplier_and_profile_relationship(async_client):
    from app.core.database import AsyncSessionLocal
    
    async with AsyncSessionLocal() as session:
        # Query a strategic supplier with its profile
        stmt = (
            select(Supplier)
            .where(Supplier.code == "SUP-001")
            .options(selectinload(Supplier.profile), selectinload(Supplier.prices))
        )
        result = await session.execute(stmt)
        supplier = result.scalar_one_or_none()
        
        assert supplier is not None
        assert supplier.name == "Apex Semiconductor Corp"
        assert supplier.tier == SupplierTier.STRATEGIC
        assert supplier.profile is not None
        assert supplier.profile.overall_risk_score == 15.0
        assert supplier.profile.operational_reliability == 96.5
        assert len(supplier.prices) > 0


@pytest.mark.asyncio
async def test_product_category_and_prices(async_client):
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        stmt = (
            select(Product)
            .where(Product.sku == "MCU-32X-PRO")
            .options(selectinload(Product.category), selectinload(Product.supplier_prices))
        )
        result = await session.execute(stmt)
        product = result.scalar_one_or_none()

        assert product is not None
        assert product.category.code == "CAT-SEMI"
        assert product.is_critical is True
        assert len(product.supplier_prices) >= 2
        
        # Verify pricing variation exists
        prices = [sp.unit_price for sp in product.supplier_prices]
        assert len(set(prices)) > 1  # Different suppliers offer different prices


@pytest.mark.asyncio
async def test_purchase_orders_and_items(async_client):
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        stmt = (
            select(PurchaseOrder)
            .options(selectinload(PurchaseOrder.items))
            .limit(5)
        )
        result = await session.execute(stmt)
        pos = result.scalars().all()

        assert len(pos) > 0
        for po in pos:
            assert len(po.items) > 0
            assert po.total_amount > 0


@pytest.mark.asyncio
async def test_governance_policies_loaded(async_client):
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Policy))
        policies = result.scalars().all()

        assert len(policies) >= 5
        policy_types = {p.policy_type for p in policies}
        assert PolicyType.MAX_SUPPLIER_ALLOCATION in policy_types
        assert PolicyType.PROCUREMENT_VALUE_THRESHOLD in policy_types
        assert PolicyType.MIN_SUPPLIER_DIVERSITY in policy_types
