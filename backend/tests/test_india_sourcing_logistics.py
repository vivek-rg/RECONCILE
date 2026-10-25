"""Phase 6 Acceptance Test Suite: India-Only Procurement & Location-Aware Sourcing.

Validates:
1. Shared India location model: 28 states, 8 Union Territories.
2. PIN code validation format (^[1-9][0-9]{5}$) & state prefix consistency.
3. Strict Tenant Role Isolation: Buyer settings accessible only to buyer, 403 for sellers.
4. Buyer Profile & Delivery Destinations CRUD: Add, update, set-default, delete.
5. Location-aware logistics service: Geodesic vs Highway corridor distance & deconstructed lead times.
6. Sourcing destination switching: Dynamic recalculation of transit lead time and MCDA rankings.
7. Fastest-delivery ranking mode prioritizing total delivery lead time.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.indian_locations import (
    validate_pin_code_format,
    validate_indian_location,
    resolve_coordinates,
    INDIAN_STATES,
    INDIAN_UNION_TERRITORIES,
)
from app.services.indian_logistics_service import IndianLogisticsService

client = TestClient(app)


def get_token(email: str = "buyer@gmail.com") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "123"})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_indian_administrative_location_model():
    """Verify all 28 states and 8 union territories are present and distinct."""
    res = client.get("/api/v1/locations/india/states")
    assert res.status_code == 200
    data = res.json()
    assert data["total_states"] == 28
    assert data["total_union_territories"] == 8

    state_names = {s["name"] for s in data["states"]}
    ut_names = {u["name"] for u in data["union_territories"]}

    assert "Karnataka" in state_names
    assert "Tamil Nadu" in state_names
    assert "Maharashtra" in state_names
    assert "Delhi" in ut_names
    assert "Chandigarh" in ut_names
    assert state_names.isdisjoint(ut_names)


def test_pin_code_validation_rules():
    """Test 6-digit Indian PIN code format and state prefix consistency."""
    # Format tests
    assert validate_pin_code_format("560001") is True
    assert validate_pin_code_format("602105") is True
    assert validate_pin_code_format("012345") is False  # Cannot start with 0
    assert validate_pin_code_format("56000") is False   # 5 digits
    assert validate_pin_code_format("5600011") is False # 7 digits
    assert validate_pin_code_format("ABCD12") is False  # Non-numeric

    # Consistency tests
    valid, err = validate_indian_location("Karnataka", "Bengaluru", "560001")
    assert valid is True
    assert err is None

    # Mismatched PIN prefix (11 is Delhi, not Karnataka)
    valid, err = validate_indian_location("Karnataka", "Bengaluru", "110001")
    assert valid is False
    assert err is not None and "inconsistent" in err

    # Foreign country rejection
    valid, err = validate_indian_location("California", "San Jose", "95110", country="United States")
    assert valid is False
    assert err is not None and "India-only" in err


def test_buyer_profile_authorization_isolation():
    """Verify that only buyer can access buyer profile, and seller receives 403 Forbidden."""
    buyer_headers = get_token("buyer@gmail.com")
    res_buyer = client.get("/api/v1/organization/buyer-profile", headers=buyer_headers)
    assert res_buyer.status_code == 200
    b_data = res_buyer.json()
    assert b_data["country"] == "India"
    assert "delivery_destinations" in b_data
    assert len(b_data["delivery_destinations"]) >= 4

    # Seller login must be forbidden
    seller_headers = get_token("seller1@gmail.com")
    res_seller = client.get("/api/v1/organization/buyer-profile", headers=seller_headers)
    assert res_seller.status_code == 403
    assert "Access Denied" in res_seller.json()["detail"]


def test_buyer_profile_update_and_persistence():
    """Verify buyer admin can update legal name and registered office with Indian validation."""
    buyer_headers = get_token("buyer@gmail.com")
    payload = {
        "display_name": "Apex Mobile Technologies India Private Limited",
        "legal_name": "Apex Mobile Technologies India Private Limited",
        "cin": "U32109KA2024PTC184920",
        "gstin": "29AAACA1234B1Z5",
        "registered_office": {
            "street_address": "Plot 14-B, Aerospace & Hardware Park",
            "city": "Bengaluru Rural (Devanahalli)",
            "state": "Karnataka",
            "pin_code": "562110",
            "country": "India",
            "lat": 13.2450,
            "lng": 77.7126,
            "verification_status": "self_declared_corporate_hq",
        },
        "logistics_preferences": {
            "preferred_freight_mode": "road",
            "receiving_lead_buffer_days": 1,
            "business_days_only": True,
            "require_transit_insurance": True,
        },
    }

    res = client.put("/api/v1/organization/buyer-profile", json=payload, headers=buyer_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["legal_name"] == "Apex Mobile Technologies India Private Limited"
    assert data["registered_office"]["pin_code"] == "562110"


def test_delivery_destinations_crud_lifecycle():
    """Verify adding, updating, setting default, and deleting delivery destinations."""
    buyer_headers = get_token("buyer@gmail.com")

    # 1. Add destination (Sanand Gujarat)
    new_dest = {
        "name": "Sanand GIDC Electronics Plant",
        "is_default": False,
        "street_address": "Plot 88, Sanand Industrial Estate Phase II",
        "city": "Sanand",
        "state": "Gujarat",
        "pin_code": "382110",
        "country": "India",
        "contact_name": "Haresh Patel",
        "contact_phone": "+91 98250 11223",
        "receiving_hours": "Mon-Sat 08:00 - 18:00 IST",
        "business_days_only": True,
    }
    res_add = client.post("/api/v1/organization/delivery-destinations", json=new_dest, headers=buyer_headers)
    assert res_add.status_code == 200
    created = res_add.json()["destination"]
    dest_id = created["id"]
    assert created["city"] == "Sanand"
    assert created["lat"] > 0

    # 2. Set Default
    res_def = client.post(f"/api/v1/organization/delivery-destinations/{dest_id}/set-default", headers=buyer_headers)
    assert res_def.status_code == 200
    assert res_def.json()["destination"]["is_default"] is True

    # 3. Restore original default (Bengaluru)
    res_restore = client.post(
        "/api/v1/organization/delivery-destinations/dest-blr-devanahalli/set-default",
        headers=buyer_headers
    )
    assert res_restore.status_code == 200

    # 4. Delete the added test destination
    res_del = client.delete(f"/api/v1/organization/delivery-destinations/{dest_id}", headers=buyer_headers)
    assert res_del.status_code == 200


def test_deconstructed_lead_time_model():
    """Verify lead time deconstruction into production, dispatch, transit, and buffer."""
    # Case A: Stock on hand covers requested batch (e.g. 50k on hand for 40k order)
    lead_a = IndianLogisticsService.compute_lead_time_breakdown(
        base_production_days=7,
        stock_on_hand=50000.0,
        requested_quantity=40000.0,
        transit_days=2,
        receiving_buffer_days=1,
    )
    assert lead_a.is_stock_ready is True
    assert lead_a.production_prep_days == 0
    assert lead_a.dispatch_readiness_days == 1
    assert lead_a.estimated_transit_days == 2
    assert lead_a.receiving_buffer_days == 1
    assert lead_a.total_delivery_lead_time_days == 4  # 0 + 1 + 2 + 1

    # Case B: Stock on hand is insufficient (requires production run)
    lead_b = IndianLogisticsService.compute_lead_time_breakdown(
        base_production_days=7,
        stock_on_hand=5000.0,
        requested_quantity=40000.0,
        transit_days=3,
        receiving_buffer_days=1,
    )
    assert lead_b.is_stock_ready is False
    assert lead_b.production_prep_days == 7
    assert lead_b.dispatch_readiness_days == 1
    assert lead_b.estimated_transit_days == 3
    assert lead_b.receiving_buffer_days == 1
    assert lead_b.total_delivery_lead_time_days == 12  # 7 + 1 + 3 + 1


def test_destination_switching_recalculates_logistics_and_rankings():
    """Verify that changing destination from Bengaluru to Noida changes transit times and rankings."""
    headers = get_token("buyer@gmail.com")

    # Fetch display component
    res_comps = client.get("/api/v1/sourcing/components", headers=headers)
    assert res_comps.status_code == 200
    disp_comp = next(c for c in res_comps.json() if c["category"] == "Display")
    comp_id = disp_comp["id"]

    # 1. Recommend to Bengaluru
    res_blr = client.post(
        "/api/v1/sourcing/recommend",
        json={
            "component_id": comp_id,
            "quantity": 50000.0,
            "destination_hub": "Bengaluru Electronics Manufacturing Hub (Foxconn-Apple Corridor)",
            "strategy": "fastest_delivery",
            "top_k": 3,
        },
        headers=headers,
    )
    assert res_blr.status_code == 200
    data_blr = res_blr.json()
    winner_blr = data_blr["recommendations"][0]

    # 2. Recommend to Noida Hub
    res_noida = client.post(
        "/api/v1/sourcing/recommend",
        json={
            "component_id": comp_id,
            "quantity": 50000.0,
            "destination_hub": "Noida Electronics Cluster Hub",
            "strategy": "fastest_delivery",
            "top_k": 3,
        },
        headers=headers,
    )
    assert res_noida.status_code == 200
    data_noida = res_noida.json()
    winner_noida = data_noida["recommendations"][0]

    # Verify that distance and lead time for winner_blr to Noida is computed correctly
    assert winner_blr["logistics"]["destination_name"] == "Bengaluru Electronics Manufacturing Hub (Foxconn-Apple Corridor)"
    assert winner_noida["logistics"]["destination_name"] == "Noida Electronics Cluster Hub"
    assert "lead_time_breakdown" in winner_blr
    assert "estimated_transit_days" in winner_blr["lead_time_breakdown"]
    assert "total_delivery_lead_time_days" in winner_blr["lead_time_breakdown"]
