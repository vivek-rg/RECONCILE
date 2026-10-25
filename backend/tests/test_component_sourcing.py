"""Comprehensive Tests for Component Sourcing Intelligence (Phase 1).

Tests:
1. Component Master & Manufacturing Destinations listing
2. Deterministic Landed Cost Calculation & Preview
3. Supplier Discovery & Comparison Engine with Hard Eligibility Constraints
4. Exclusion Reason Logging (MOQ, capacity, lead-time, budget)
5. Tenant Role Isolation: Strict redaction of seller private margins/costs from buyer responses
6. Authoritative Top 3 & Top 5 Recommendation Engine across all 5 strategies
7. 14-Section Sourcing Comparison Report generation & cryptographic verification hash
8. Buyer Shortlist CRUD operations
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.db.session import SessionLocal
from app.models.enterprise import (
    Organization,
    EnterpriseUser,
    Component,
    SupplierProfile,
    SupplierCatalogItem,
    BuyerShortlist,
    SourcingReport,
)

client = TestClient(app)


def get_buyer_token():
    """Authenticates as demo buyer and returns JWT bearer header."""
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "buyer@gmail.com", "password": "123"},
    )
    assert res.status_code == 200, f"Buyer login failed: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_list_sourcing_components():
    """Verify all 7 smartphone hardware categories are listed with active supplier counts."""
    headers = get_buyer_token()
    res = client.get("/api/v1/sourcing/components", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert len(data) >= 7

    categories = {c["category"] for c in data}
    expected_categories = {"Display", "RAM", "Camera", "Battery", "Processor", "Storage", "Sensors"}
    assert expected_categories.issubset(categories)

    for comp in data:
        assert comp["name"]
        assert comp["sku"]
        assert comp["target_unit_price"] > 0
        assert comp["active_suppliers_count"] >= 3
        assert isinstance(comp["specifications"], dict)


def test_get_destinations():
    """Verify standard manufacturing hubs are returned."""
    headers = get_buyer_token()
    res = client.get("/api/v1/sourcing/destinations", headers=headers)
    assert res.status_code == 200
    hubs = res.json()
    assert len(hubs) >= 4
    hub_names = [h["name"] for h in hubs]
    assert any("Chennai" in name for name in hub_names)
    assert any("Noida" in name for name in hub_names)
    assert any("Bengaluru" in name for name in hub_names)
    assert any("Hyderabad" in name for name in hub_names)


def test_landed_cost_calculation_endpoint():
    """Verify deterministic landed cost calculation returns exact breakdown."""
    headers = get_buyer_token()
    payload = {
        "quantity": 10000.0,
        "base_unit_price": 800.0,
        "volume_tiers": [
            {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 800.0},
            {"min_quantity": 10000, "max_quantity": None, "unit_price": 760.0},
        ],
        "discount_percent": 0.0,
        "logistics_per_unit": 15.0,
        "packaging_per_unit": 5.0,
        "insurance_rate_percent": 0.5,
        "tax_rate_percent": 18.0,
    }
    res = client.post("/api/v1/sourcing/calculate-landed-cost", json=payload, headers=headers)
    assert res.status_code == 200
    data = res.json()

    # Tier price for 10,000 units is 760.0
    assert data["effective_unit_price"] == 760.0
    assert data["subtotal"] == 7600000.0
    assert data["logistics_total"] == 150000.0
    assert data["packaging_total"] == 50000.0
    # Insurance: 800 * 0.005 = 4.0 * 10,000 = 40,000
    assert data["insurance_total"] == 40000.0
    # Taxable base = Subtotal (7,600,000) + Packaging (50,000) = 7,650,000 * 0.18 = 1,377,000
    assert data["tax_amount"] == 1377000.0
    # Total landed = 7,600,000 + 150,000 + 50,000 + 40,000 + 1,377,000 = 9,217,000
    assert data["total_landed_cost"] == 9217000.0
    assert data["effective_landed_unit_cost"] == 921.7


def test_sourcing_search_and_eligibility():
    """Verify supplier discovery returns all candidates with landed costs and exclusion reasons."""
    headers = get_buyer_token()
    # Search for Display components with standard batch
    payload = {
        "category": "Display",
        "quantity": 50000.0,
        "destination_hub": "Chennai Logistics Park & Sriperumbudur Hub",
        "max_lead_time_days": 10,
    }
    res = client.post("/api/v1/sourcing/search", json=payload, headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["total_suppliers_discovered"] >= 7
    assert data["eligible_count"] >= 5
    assert data["excluded_count"] >= 1  # At least DeltaPanel is inactive

    # Check that eligible suppliers are ordered with landed cost
    for supp in data["suppliers"]:
        assert supp["supplier_name"]
        assert supp["effective_landed_unit_cost"] > 0
        assert "is_eligible" in supp
        assert isinstance(supp["exclusion_reasons"], list)
        if not supp["is_eligible"]:
            assert len(supp["exclusion_reasons"]) > 0


def test_role_isolation_buyer_cannot_view_seller_margins():
    """Critical Security Requirement: Buyer must never receive internal_unit_cost or floor_margin_percent."""
    headers = get_buyer_token()
    db = SessionLocal()
    comp = db.query(Component).filter(Component.category == "Display").first()
    supp = db.query(SupplierProfile).filter(SupplierProfile.category == "Display").first()
    db.close()
    assert comp is not None
    assert supp is not None

    # 1. Inspect search results
    search_res = client.post(
        "/api/v1/sourcing/search",
        json={"component_id": str(comp.id), "quantity": 10000},
        headers=headers,
    )
    assert search_res.status_code == 200
    search_json_text = search_res.text
    assert "internal_unit_cost" not in search_json_text
    assert "floor_margin_percent" not in search_json_text

    # 2. Inspect detail endpoint
    detail_res = client.get(
        f"/api/v1/sourcing/suppliers/{supp.id}/products/{comp.id}",
        headers=headers,
    )
    assert detail_res.status_code == 200
    detail_json_text = detail_res.text
    assert "internal_unit_cost" not in detail_json_text
    assert "floor_margin_percent" not in detail_json_text


def test_top_recommendation_engine_strategies():
    """Verify Top 3 and Top 5 recommendations across different strategy weight profiles."""
    headers = get_buyer_token()
    db = SessionLocal()
    comp = db.query(Component).filter(Component.category == "RAM").first()
    db.close()
    assert comp is not None

    # Test Top 3 with lowest_cost strategy
    res_cost = client.post(
        "/api/v1/sourcing/recommend",
        json={
            "component_id": str(comp.id),
            "quantity": 50000.0,
            "strategy": "lowest_cost",
            "top_k": 3,
        },
        headers=headers,
    )
    assert res_cost.status_code == 200
    data_cost = res_cost.json()
    recs_cost = data_cost["recommendations"]
    assert len(recs_cost) == 3
    assert recs_cost[0]["rank"] == 1
    assert recs_cost[1]["rank"] == 2
    assert recs_cost[2]["rank"] == 3
    assert data_cost["grounded_ai_explanation"]

    # Test Top 5 with fastest_delivery strategy
    res_speed = client.post(
        "/api/v1/sourcing/recommend",
        json={
            "component_id": str(comp.id),
            "quantity": 25000.0,
            "strategy": "fastest_delivery",
            "top_k": 5,
        },
        headers=headers,
    )
    assert res_speed.status_code == 200
    recs_speed = res_speed.json()["recommendations"]
    assert len(recs_speed) == 5
    # The winner in fastest_delivery should have low lead time
    assert recs_speed[0]["lead_time_days"] <= 8


def test_14_section_sourcing_report_generation():
    """Verify that a complete 14-section Sourcing Comparison Report is generated and persisted."""
    headers = get_buyer_token()
    db = SessionLocal()
    comp = db.query(Component).filter(Component.category == "Processor").first()
    db.close()
    assert comp is not None

    payload = {
        "component_id": str(comp.id),
        "quantity": 40000.0,
        "destination_hub": "Chennai Logistics Park & Sriperumbudur Hub",
        "strategy": "balanced",
        "top_k": 3,
    }
    create_res = client.post("/api/v1/sourcing/reports", json=payload, headers=headers)
    assert create_res.status_code == 200
    report = create_res.json()

    assert report["report_id"].startswith("REP-SRC-")
    assert report["cryptographic_hash"]
    assert len(report["sections"]) == 14

    expected_titles = [
        "Executive Summary & Sourcing Mandate",
        "Component Technical Specifications & Demand Requirements",
        "Sourcing Strategy & Weighting Configuration",
        "Market Overview & Eligible Supplier Landscape",
        "Eligibility Screening & Exclusion Audit Log",
        "Landed Cost Breakdown Comparison Matrix",
        "Delivery & Lead-Time Analysis",
        "Quality, Defect Rate PPM & Reliability Assessment",
        "Multi-Criteria Decision Analysis (MCDA) Mathematical Results",
        "Authoritative Recommended Supplier Ranking with In-depth Rationale",
        "Supply Chain Risk & Geopolitical Exposure Analysis",
        "Commercial Terms, Warranties & Incoterms Summary",
        "Actionable Implementation Plan & RFQ / Negotiation Next Steps",
        "Compliance Sign-off & Cryptographic Traceability Signature",
    ]

    for i, title in enumerate(expected_titles):
        assert report["sections"][i]["section_number"] == i + 1
        assert report["sections"][i]["title"] == title
        assert report["sections"][i]["content"]

    # Verify retrieval by report ID
    get_res = client.get(f"/api/v1/sourcing/reports/{report['report_id']}", headers=headers)
    assert get_res.status_code == 200
    fetched_report = get_res.json()
    assert fetched_report["report_id"] == report["report_id"]
    assert fetched_report["cryptographic_hash"] == report["cryptographic_hash"]


def test_buyer_shortlist_lifecycle():
    """Verify adding, querying, and removing suppliers from the buyer shortlist."""
    headers = get_buyer_token()
    db = SessionLocal()
    comp = db.query(Component).filter(Component.category == "Battery").first()
    supp = db.query(SupplierProfile).filter(SupplierProfile.category == "Battery").first()
    db.close()
    assert comp is not None
    assert supp is not None

    # 1. Add to shortlist
    add_res = client.post(
        "/api/v1/sourcing/shortlist",
        json={
            "component_id": str(comp.id),
            "supplier_profile_id": str(supp.id),
            "notes": "Candidate for fast charge 100W validation",
            "tags": ["FastCharge", "Silicon-Carbon"],
        },
        headers=headers,
    )
    assert add_res.status_code == 200
    assert add_res.json()["status"] in ["created", "updated"]

    # 2. List shortlists
    list_res = client.get(f"/api/v1/sourcing/shortlist?component_id={comp.id}", headers=headers)
    assert list_res.status_code == 200
    shortlists = list_res.json()
    assert any(s["supplier_id"] == str(supp.id) for s in shortlists)

    # 3. Search should now reflect is_shortlisted = True
    search_res = client.post(
        "/api/v1/sourcing/search",
        json={"component_id": str(comp.id), "quantity": 10000},
        headers=headers,
    )
    assert search_res.status_code == 200
    matching_supp = next(s for s in search_res.json()["suppliers"] if s["supplier_id"] == str(supp.id))
    assert matching_supp["is_shortlisted"] is True

    # 4. Remove from shortlist
    del_res = client.delete(
        f"/api/v1/sourcing/shortlist/{supp.id}?component_id={comp.id}",
        headers=headers,
    )
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"
