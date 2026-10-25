"""Automated Acceptance Tests for Multi-Agent AI Negotiation & Supabase Architecture (Phase 2).

Tests:
1. Campaign creation and draft validation with technical specs and commercial boundaries.
2. Explicit human approval gate before external supplier RFQs are dispatched.
3. Multi-supplier parallel negotiation session generation with deterministic baseline quotes.
4. Autonomous Supplier-Side Agent margin defense (protecting confidential floor prices).
5. Buyer-Side Agent stepped counteroffer rounds and escalation when breaching discount thresholds.
6. Seller confidential negotiation policies and internal costs are strictly redacted from buyer API responses.
7. Final deal award, Purchase Order generation, and immutable Decision Ledger record creation.
8. Scheduled sourcing refresh reviews (monthly/quarterly) configuration and persistence.
"""

import pytest
import uuid
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.db.session import SessionLocal
from app.models.enterprise import (
    Organization,
    Component,
    SupplierProfile,
    NegotiationCampaign,
    Negotiation,
    NegotiationMessage,
    DecisionLedger,
    ScheduledSourcingReview,
)

client = TestClient(app)


def get_buyer_token():
    """Authenticates as demo smartphone buyer and returns JWT bearer header."""
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "buyer@gmail.com", "password": "123"},
    )
    assert res.status_code == 200, f"Buyer login failed: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def get_seller_token():
    """Authenticates as seller1 user."""
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "seller1@gmail.com", "password": "123"},
    )
    assert res.status_code == 200, f"Seller login failed: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_negotiation_campaign_draft():
    """Verify buyer can create a negotiation campaign in draft state with commercial constraints."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    try:
        display_comp = db.query(Component).filter(Component.category == "Display").first()
        assert display_comp is not None, "Display component must exist in test database"

        # Select 5 eligible suppliers offering displays
        suppliers = (
            db.query(SupplierProfile)
            .filter(SupplierProfile.category == "Display")
            .limit(5)
            .all()
        )
        assert len(suppliers) >= 5, f"Expected at least 5 display suppliers, found {len(suppliers)}"
        supplier_ids = [str(s.id) for s in suppliers]

        payload = {
            "name": "Q3 2026 Smartphone AMOLED Sourcing Campaign",
            "component_id": str(display_comp.id),
            "target_quantity": 25000,
            "target_unit_price": 42.00,
            "max_acceptable_landed_cost": 49.50,
            "destination_hub": "Chennai Logistics Park & Sriperumbudur Hub",
            "required_delivery_date": "2026-11-30",
            "permitted_negotiation_range_pct": 15.0,
            "payment_terms_preference": "Net 45",
            "allow_supplier_splitting": False,
            "selected_supplier_ids": supplier_ids,
        }

        res = client.post("/api/v1/negotiation/campaigns", json=payload, headers=headers)
        assert res.status_code == 201, f"Campaign creation failed: {res.text}"
        data = res.json()
        assert data["id"]
        assert data["status"] == "draft"
        assert data["target_quantity"] == 25000
        assert data["target_unit_price"] == 42.00
        assert len(data["selected_supplier_ids"]) == 5

        # Verify persisted in database
        camp = db.query(NegotiationCampaign).filter(NegotiationCampaign.id == data["id"]).first()
        assert camp is not None
        assert camp.status == "draft"
    finally:
        db.close()


def test_campaign_approval_gate_and_launch():
    """Verify campaign cannot negotiate until human approves; approval creates multi-supplier sessions."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    try:
        display_comp = db.query(Component).filter(Component.category == "Display").first()
        suppliers = db.query(SupplierProfile).filter(SupplierProfile.category == "Display").limit(5).all()
        supplier_ids = [str(s.id) for s in suppliers]

        # 1. Create campaign
        create_res = client.post(
            "/api/v1/negotiation/campaigns",
            json={
                "name": "Flagship 120Hz Display Procurement Campaign",
                "component_id": str(display_comp.id),
                "target_quantity": 10000,
                "target_unit_price": 45.00,
                "max_acceptable_landed_cost": 50.00,
                "destination_hub": "Chennai Logistics Park & Sriperumbudur Hub",
                "required_delivery_date": "2026-12-15",
                "permitted_negotiation_range_pct": 12.0,
                "payment_terms_preference": "Net 30",
                "allow_supplier_splitting": False,
                "selected_supplier_ids": supplier_ids,
            },
            headers=headers,
        )
        assert create_res.status_code == 201
        campaign_id = create_res.json()["id"]

        # 2. Check overview before approval: status is draft
        overview_pre = client.get(f"/api/v1/negotiation/campaigns/{campaign_id}", headers=headers)
        assert overview_pre.status_code == 200
        assert overview_pre.json()["status"] == "draft"
        assert overview_pre.json()["requests_sent"] == 0

        # 3. Explicit Human Approval Gate
        approve_res = client.post(
            f"/api/v1/negotiation/campaigns/{campaign_id}/approve",
            headers=headers,
        )
        assert approve_res.status_code == 200, f"Approval failed: {approve_res.text}"
        appr_data = approve_res.json()
        assert appr_data["status"] == "active"
        assert appr_data["approved_by"] == "buyer@gmail.com"
        assert len(appr_data["created_sessions"]) == 5

        # 4. Check overview after approval: active with 5 competing supplier sessions
        overview_post = client.get(f"/api/v1/negotiation/campaigns/{campaign_id}", headers=headers)
        assert overview_post.status_code == 200
        post_data = overview_post.json()
        assert post_data["status"] == "active"
        assert post_data["requests_sent"] == 5
        assert post_data["responses_received"] == 5
        assert len(post_data["negotiations"]) == 5

        # Verify initial quotation terms and landed cost are populated
        for neg in post_data["negotiations"]:
            assert neg["initial_quoted_price"] > 0
            assert neg["current_offered_price"] > 0
            assert neg["landed_unit_cost"] > neg["current_offered_price"]  # includes freight, duty, tax
            assert neg["supplier_name"]
            assert neg["status"] == "active"
    finally:
        db.close()


def test_supplier_confidential_margins_isolated_from_buyer():
    """Verify seller floor margins and internal costs are NEVER returned in buyer responses."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    try:
        campaign = (
            db.query(NegotiationCampaign)
            .filter(NegotiationCampaign.status == "active")
            .order_by(NegotiationCampaign.created_at.desc())
            .first()
        )
        assert campaign is not None

        overview = client.get(f"/api/v1/negotiation/campaigns/{campaign.id}", headers=headers).json()
        negotiation = overview["negotiations"][0]

        # Verify no confidential margin fields exist in buyer payload
        assert "internal_unit_cost" not in negotiation
        assert "floor_margin_percent" not in negotiation
        assert "min_acceptable_price" not in negotiation

        # Verify messages endpoint also hides seller internal margins
        neg_id = negotiation["id"]
        msg_res = client.get(f"/api/v1/negotiation/sessions/{neg_id}/messages", headers=headers)
        assert msg_res.status_code == 200
        messages = msg_res.json()["messages"]
        for msg in messages:
            terms = msg.get("structured_terms") or {}
            assert "floor_margin_percent" not in terms
            assert "internal_unit_cost" not in terms
    finally:
        db.close()


def test_buyer_stepped_counteroffer_and_supplier_agent_defense():
    """Verify autonomous counteroffer round: buyer makes stepped counter, supplier defends floor margin."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    try:
        campaign = (
            db.query(NegotiationCampaign)
            .filter(NegotiationCampaign.status == "active")
            .order_by(NegotiationCampaign.created_at.desc())
            .first()
        )
        assert campaign is not None

        overview = client.get(f"/api/v1/negotiation/campaigns/{campaign.id}", headers=headers).json()
        active_negs = [n for n in overview["negotiations"] if n["status"] == "active"]
        assert len(active_negs) >= 2, f"Expected at least 2 active negotiations, found {len(active_negs)}"
        neg = active_negs[0]
        neg2 = active_negs[1]
        initial_price = neg["initial_quoted_price"]
        neg_id = neg["id"]

        # Case 1: Buyer proposes a reasonable 4% discount counteroffer
        counter_price = round(initial_price * 0.96, 2)
        res = client.post(
            f"/api/v1/negotiation/sessions/{neg_id}/counter",
            json={"counter_price": counter_price},
            headers=headers,
        )
        assert res.status_code == 200, f"Counteroffer failed: {res.text}"
        data = res.json()
        assert data["negotiation_id"] == neg_id
        assert data["buyer_counter_price"] == counter_price
        assert data["round_number"] == 2
        assert data["supplier_offered_price"] <= initial_price
        # Supplier meets partway or accepts if above floor
        assert data["response_type"] in ["SUPPLIER_COUNTEROFFER", "ACCEPTANCE_PROPOSAL"]

        # Case 2: Buyer attempts a 50% discount exceeding authorized mandate -> escalates to human
        predatory_price = round(initial_price * 0.50, 2)
        res_predatory = client.post(
            f"/api/v1/negotiation/sessions/{neg_id}/counter",
            json={"counter_price": predatory_price},
            headers=headers,
        )
        assert res_predatory.status_code == 200
        data_p = res_predatory.json()
        assert data_p["status"] == "escalated_to_human"
        assert "exceeds authorized mandate" in data_p["message"].lower()

        # Case 3: On another competing supplier, buyer offers an aggressive 11% discount within mandate
        neg2_id = neg2["id"]
        neg2_initial = neg2["initial_quoted_price"]
        aggressive_price = round(neg2_initial * 0.89, 2)
        res_aggressive = client.post(
            f"/api/v1/negotiation/sessions/{neg2_id}/counter",
            json={"counter_price": aggressive_price},
            headers=headers,
        )
        assert res_aggressive.status_code == 200
        data_a = res_aggressive.json()
        assert data_a["response_type"] in ["SUPPLIER_COUNTEROFFER", "ACCEPTANCE_PROPOSAL"]
        assert data_a["supplier_offered_price"] >= aggressive_price
    finally:
        db.close()


def test_final_deal_acceptance_and_po_generation():
    """Verify buyer can accept final negotiated terms, generating Purchase Order and Decision Ledger entry."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    try:
        campaign = (
            db.query(NegotiationCampaign)
            .filter(NegotiationCampaign.status == "active")
            .order_by(NegotiationCampaign.created_at.desc())
            .first()
        )
        assert campaign is not None

        overview = client.get(f"/api/v1/negotiation/campaigns/{campaign.id}", headers=headers).json()
        active_negs = [n for n in overview["negotiations"] if n["status"] == "active"]
        neg = active_negs[0] if active_negs else overview["negotiations"][0]
        neg_id = neg["id"]

        accept_res = client.post(
            f"/api/v1/negotiation/sessions/{neg_id}/accept",
            json={"quantity": 10000},
            headers=headers,
        )
        assert accept_res.status_code == 200, f"Accept failed: {accept_res.text}"
        acc_data = accept_res.json()
        assert acc_data["status"] == "agreed"
        assert acc_data["po_number"].startswith("PO-")
        assert acc_data["total_amount"] > 0
        assert acc_data["agreed_unit_price"] > 0

        # Verify Decision Ledger contains cryptographic audit record
        ledger = db.query(DecisionLedger).filter(DecisionLedger.entity_id == neg_id).first()
        assert ledger is not None
        assert ledger.trigger == "BUYER_AWARD"
        assert ledger.final_decision == "APPROVED"
        assert ledger.expected_financial_impact >= 0
    finally:
        db.close()


def test_scheduled_sourcing_refresh():
    """Verify configuration and persistence of scheduled recurring sourcing reviews."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    try:
        display_comp = db.query(Component).filter(Component.category == "Display").first()
        assert display_comp is not None

        review_payload = {
            "name": "Quarterly AMOLED Display Market Refresh",
            "cadence": "quarterly",
            "component_id": str(display_comp.id),
            "baseline_unit_price": 45.00,
            "target_quantity": 25000,
            "price_delta_alert_pct": 5.0,
            "lead_time_alert_days": 7,
            "alert_email": "procurement-alerts@apexmobile.com",
        }

        create_res = client.post(
            "/api/v1/negotiation/scheduled-reviews",
            json=review_payload,
            headers=headers,
        )
        assert create_res.status_code == 201, f"Scheduled review creation failed: {create_res.text}"
        review_data = create_res.json()
        assert review_data["id"]
        assert review_data["cadence"] == "quarterly"
        assert review_data["status"] == "scheduled"
        assert review_data["baseline_unit_price"] == 45.00

        # List scheduled reviews
        list_res = client.get("/api/v1/negotiation/scheduled-reviews", headers=headers)
        assert list_res.status_code == 200
        reviews = list_res.json()
        assert len(reviews) >= 1
        assert any(r["name"] == "Quarterly AMOLED Display Market Refresh" for r in reviews)
    finally:
        db.close()
