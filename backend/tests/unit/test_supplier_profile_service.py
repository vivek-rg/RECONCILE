"""Unit tests for SupplierProfileService"""
import pytest
from app.core.database import AsyncSessionLocal
from app.services.supplier_profile import supplier_profile_service
from app.models.supplier import SupplierTier


@pytest.mark.asyncio
async def test_list_suppliers_filter():
    async with AsyncSessionLocal() as session:
        all_sups = await supplier_profile_service.list_suppliers(session)
        assert len(all_sups) >= 20

        strategic_sups = await supplier_profile_service.list_suppliers(session, tier=SupplierTier.STRATEGIC.value)
        assert len(strategic_sups) >= 3
        for s in strategic_sups:
            assert s.tier == SupplierTier.STRATEGIC


@pytest.mark.asyncio
async def test_supplier_digital_profile_360():
    async with AsyncSessionLocal() as session:
        profile = await supplier_profile_service.get_supplier_digital_profile(session, "SUP-001")
        assert profile is not None
        assert profile.code == "SUP-001"
        assert profile.name == "Apex Semiconductor Corp"
        assert profile.overall_risk_score == 15.0
        assert profile.operational_reliability == 96.5
        assert len(profile.supplied_products) > 0
        assert len(profile.performance_trends) >= 3
        assert len(profile.alternatives_by_product) > 0

        # Check alternative candidate discovery
        first_product_alts = profile.alternatives_by_product[0]
        assert len(first_product_alts.alternatives) > 0
        top_alt = first_product_alts.alternatives[0]
        assert top_alt.suitability_score > 0
        assert top_alt.supplier_code != "SUP-001"


@pytest.mark.asyncio
async def test_product_sourcing_detail():
    async with AsyncSessionLocal() as session:
        detail = await supplier_profile_service.get_product_sourcing_detail(session, "MCU-32X-PRO")
        assert detail is not None
        assert detail.sku == "MCU-32X-PRO"
        assert detail.days_of_supply > 0
        assert detail.stock_status in ["HEALTHY", "LOW_STOCK", "CRITICAL_SHORTAGE", "EXCESS"]
        assert len(detail.suppliers) >= 2
        assert detail.primary_supplier_code is not None
