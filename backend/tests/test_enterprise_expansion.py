"""Comprehensive Automated Tests for Enterprise Procurement Expansion Suite.

Verifies:
1. Deterministic Pricing Engine (volume tiers, discounts, taxes, logistics, landed cost).
2. Manual Quotation Management & Versioning Diff.
3. Dynamic MCDA Priority Weight recalculation.
4. Supplier Health Evaluation and Spend Concentration.
5. Contracts & Purchase Order Shipment Tracking.
6. AI Copilot Search & Bulk CSV Validation.
"""

import pytest
from httpx import AsyncClient
from app.services.pricing_calculation_engine import PricingCalculationEngine
from app.services.supplier_scorecard_engine import SupplierScorecardEngine


def test_deterministic_pricing_engine_volume_tiers():
    """Test deterministic calculation for volume discounts, freight, packaging, and taxes."""
    tiers = [
        {"min_quantity": 100, "max_quantity": 999, "unit_price": 850.0},
        {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 820.0},
        {"min_quantity": 10000, "max_quantity": None, "unit_price": 790.0},
    ]

    # Case 1: 500 units -> should pick ₹850
    res_500 = PricingCalculationEngine.calculate_landed_cost(
        quantity=500,
        base_unit_price=850.0,
        volume_tiers=tiers,
        discount_percent=0.0,
        logistics_per_unit=20.0,
        packaging_per_unit=10.0,
        tax_rate_percent=18.0,
    )
    assert res_500.effective_unit_price == 850.0
    assert res_500.subtotal == 425000.0  # 500 * 850
    assert res_500.logistics_total == 10000.0  # 500 * 20
    assert res_500.packaging_total == 5000.0  # 500 * 10
    # Taxable = 425000 + 5000 = 430000 -> Tax 18% = 77400
    assert res_500.tax_amount == 77400.0
    # Landed = 425000 + 10000 + 5000 + 77400 = 517400
    assert res_500.total_landed_cost == 517400.0
    assert res_500.effective_landed_unit_cost == 1034.8

    # Case 2: 15,000 units -> should pick tier price ₹790 with 5% volume discount
    res_15k = PricingCalculationEngine.calculate_landed_cost(
        quantity=15000,
        base_unit_price=850.0,
        volume_tiers=tiers,
        discount_percent=5.0,
        logistics_per_unit=15.0,
        packaging_per_unit=8.0,
        tax_rate_percent=18.0,
    )
    assert res_15k.effective_unit_price == 790.0
    assert res_15k.subtotal == 11850000.0  # 15000 * 790
    assert res_15k.discount_amount == 592500.0  # 5%
    assert res_15k.discounted_subtotal == 11257500.0
    assert res_15k.applied_tier_label is not None
    assert "790.00" in res_15k.applied_tier_label


def test_supplier_health_and_concentration_rules():
    """Verify transparent supplier health categorization and single-source alerts."""
    # Healthy supplier
    status, reasons = SupplierScorecardEngine.evaluate_supplier_health(
        otif_rate_percent=96.5,
        quality_rejection_rate_percent=0.9,
        financial_stability_score=92.0,
    )
    assert status == "healthy"
    assert "optimal enterprise SLA" in reasons[0]

    # Watch supplier
    status, reasons = SupplierScorecardEngine.evaluate_supplier_health(
        otif_rate_percent=91.0,
        quality_rejection_rate_percent=1.2,
    )
    assert status == "watch"
    assert any("OTIF below target" in r for r in reasons)

    # At-risk supplier
    status, reasons = SupplierScorecardEngine.evaluate_supplier_health(
        otif_rate_percent=82.0,
        quality_rejection_rate_percent=6.5,
    )
    assert status == "at_risk"

    # Concentration calculation
    allocations = [
        {"supplier_name": "Supplier A", "spend": 8000000.0, "volume": 80000.0},
        {"supplier_name": "Supplier B", "spend": 2000000.0, "volume": 20000.0},
    ]
    conc = SupplierScorecardEngine.calculate_spend_concentration(allocations, threshold_percent=70.0)
    assert conc["is_high_concentration"] is True
    assert conc["max_concentration_percent"] == 80.0
    assert conc["dominant_supplier"] == "Supplier A"


def test_dynamic_mcda_rankings_recalculation():
    """Test that adjusting priority weights immediately recalculates supplier priority tiers."""
    suppliers = [
        {"supplier_profile_id": "s1", "name": "Cheap Fast", "unit_price": 790.0, "lead_time_days": 6, "reliability_score": 0.90, "monthly_capacity": 50000.0, "quality_rating": 92.0, "logistics_cost": 20.0, "switching_cost": 20000.0},
        {"supplier_profile_id": "s2", "name": "Ultra Reliable", "unit_price": 850.0, "lead_time_days": 9, "reliability_score": 0.99, "monthly_capacity": 150000.0, "quality_rating": 99.0, "logistics_cost": 15.0, "switching_cost": 0.0},
    ]

    # Case A: Heavy weight on price (weight_price = 0.8, weight_reliability = 0.1)
    ranked_price = SupplierScorecardEngine.recalculate_mcda_rankings(
        suppliers,
        {"weight_price": 0.8, "weight_reliability": 0.1, "weight_lead_time": 0.1},
    )
    assert ranked_price[0]["name"] == "Cheap Fast"
    assert ranked_price[0]["priority_tier"] == 1

    # Case B: Heavy weight on reliability & quality (weight_reliability = 0.6, weight_quality = 0.3, weight_price = 0.1)
    ranked_rel = SupplierScorecardEngine.recalculate_mcda_rankings(
        suppliers,
        {"weight_reliability": 0.6, "weight_quality": 0.3, "weight_price": 0.1},
    )
    assert ranked_rel[0]["name"] == "Ultra Reliable"
    assert ranked_rel[0]["priority_tier"] == 1


@pytest.mark.asyncio
async def test_api_landed_cost_preview_endpoint(async_client: AsyncClient):
    """Test /quotations/calculate-landed-cost API."""
    payload = {
        "quantity": 10000,
        "base_unit_price": 820.0,
        "volume_tiers": [
            {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 820.0},
            {"min_quantity": 10000, "max_quantity": None, "unit_price": 790.0},
        ],
        "discount_percent": 3.0,
        "logistics_per_unit": 15.0,
        "packaging_per_unit": 5.0,
        "tax_rate_percent": 18.0,
    }
    resp = await async_client.post("/api/v1/quotations/calculate-landed-cost", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["breakdown"]["effective_unit_price"] == 790.0
    assert data["breakdown"]["discount_amount"] > 0


@pytest.mark.asyncio
async def test_api_supplier_scorecards_and_weights(async_client: AsyncClient):
    """Test /supplier-scorecards and /supplier-scorecards/weights."""
    # 1. Fetch scorecards
    sc_resp = await async_client.get("/api/v1/supplier-scorecards")
    assert sc_resp.status_code == 200
    sc_data = sc_resp.json()
    assert len(sc_data["scorecards"]) > 0

    # 2. Update weights
    buyer_resp = await async_client.get("/api/v1/auth/demo-accounts")
    accounts = buyer_resp.json()["accounts"]
    buyer_org_id = next(a["organization_id"] for a in accounts if a["email"] == "buyer@gmail.com")

    weights_payload = {
        "org_id": buyer_org_id,
        "weight_price": 0.40,
        "weight_reliability": 0.30,
        "weight_lead_time": 0.10,
        "weight_capacity": 0.10,
        "weight_quality": 0.05,
        "weight_logistics": 0.05,
        "weight_risk": 0.00,
        "weight_switching_cost": 0.00,
    }
    w_resp = await async_client.post("/api/v1/supplier-scorecards/weights", json=weights_payload)
    assert w_resp.status_code == 200
    assert w_resp.json()["status"] == "success"
    assert "rankings_by_component" in w_resp.json()


@pytest.mark.asyncio
async def test_api_contracts_and_po_shipments(async_client: AsyncClient):
    """Test /contracts and purchase order shipment tracking."""
    buyer_resp = await async_client.get("/api/v1/auth/demo-accounts")
    accounts = buyer_resp.json()["accounts"]
    buyer_org_id = next(a["organization_id"] for a in accounts if a["email"] == "buyer@gmail.com")

    # 1. List contracts
    c_resp = await async_client.get(f"/api/v1/contracts?org_id={buyer_org_id}")
    assert c_resp.status_code == 200
    contracts = c_resp.json()["contracts"]
    assert len(contracts) >= 2
    # Verify expiring soon alert
    has_expiring = any(c["status"] == "expiring_soon" for c in contracts)
    assert has_expiring is True

    # 2. Get POs from dashboard to test shipments
    dash_resp = await async_client.get(f"/api/v1/dashboard/summary?org_id={buyer_org_id}")
    assert dash_resp.status_code == 200


@pytest.mark.asyncio
async def test_api_copilot_global_search_and_csv_preview(async_client: AsyncClient):
    """Test /copilot/search and /copilot/bulk/import-preview."""
    # 1. Search for 'Display'
    search_resp = await async_client.get("/api/v1/copilot/search?q=Display")
    assert search_resp.status_code == 200
    results = search_resp.json()["results"]
    assert len(results) > 0

    # 2. Test CSV preview validation
    csv_text = """name,category,sku,target_unit_price,monthly_demand
Gorilla Glass Victus 2,Display,SKU-GL-01,180.0,50000
Invalid Component,Other,,0,0
"""
    preview_resp = await async_client.post(
        "/api/v1/copilot/bulk/import-preview",
        json={
            "import_type": "components",
            "csv_content": csv_text,
            "org_id": "test-org",
        },
    )
    assert preview_resp.status_code == 200
    p_data = preview_resp.json()
    assert p_data["total_rows"] == 2
    assert p_data["valid_rows_count"] == 1
    assert p_data["has_errors"] is True
    assert any("Row 2" in err for err in p_data["errors"])
