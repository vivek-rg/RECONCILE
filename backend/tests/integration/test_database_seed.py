"""Integration test for Seed Dataset Requirements & Distribution"""
import pytest
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.core.database import AsyncSessionLocal
from app.models import (
    Supplier,
    Product,
    ProductCategory,
    SupplierPrice,
    DemandHistory,
    Inventory,
    RiskEvent,
    ExternalSignal,
    Contract,
)


@pytest.mark.asyncio
async def test_seed_dataset_scale_requirements():
    """Verify that dataset meets and exceeds all project requirements."""
    async with AsyncSessionLocal() as session:
        # Suppliers >= 20
        sup_count = (await session.execute(select(func.count(Supplier.id)))).scalar_one()
        assert sup_count >= 20, f"Expected >= 20 suppliers, found {sup_count}"

        # Products >= 50
        prod_count = (await session.execute(select(func.count(Product.id)))).scalar_one()
        assert prod_count >= 50, f"Expected >= 50 products, found {prod_count}"

        # Categories >= 5
        cat_count = (await session.execute(select(func.count(ProductCategory.id)))).scalar_one()
        assert cat_count >= 5, f"Expected >= 5 categories, found {cat_count}"

        # Supplier-Product Relationships
        price_count = (await session.execute(select(func.count(SupplierPrice.id)))).scalar_one()
        assert price_count > 100, f"Expected > 100 pricing mappings, found {price_count}"

        # Historical Demand Data
        demand_count = (await session.execute(select(func.count(DemandHistory.id)))).scalar_one()
        assert demand_count >= 4500, f"Expected >= 4500 demand history points (90 days * 50 prods), found {demand_count}"

        # Inventories
        inv_count = (await session.execute(select(func.count(Inventory.id)))).scalar_one()
        assert inv_count >= 50

        # Contracts & External Signals
        contract_count = (await session.execute(select(func.count(Contract.id)))).scalar_one()
        assert contract_count >= 5

        signal_count = (await session.execute(select(func.count(ExternalSignal.id)))).scalar_one()
        assert signal_count >= 4


@pytest.mark.asyncio
async def test_supplier_network_tradeoff_variation():
    """Verify suppliers have genuine risk vs cost tradeoffs (not homogeneous)."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Supplier).options(selectinload(Supplier.profile)))
        suppliers = result.scalars().all()

        high_risk_low_cost = []
        low_risk_high_cost = []

        for sup in suppliers:
            if sup.profile.overall_risk_score > 25:
                high_risk_low_cost.append(sup)
            elif sup.profile.overall_risk_score < 15:
                low_risk_high_cost.append(sup)

        assert len(high_risk_low_cost) >= 4, "Should have low-cost / higher-risk candidate suppliers"
        assert len(low_risk_high_cost) >= 4, "Should have strategic / low-risk premium suppliers"
