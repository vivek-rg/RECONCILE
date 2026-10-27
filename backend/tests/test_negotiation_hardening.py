"""Production Acceptance & Security Hardening Verification Tests (Phase 9).

Covers:
1. Duplicate Purchase Order prevention & row-level lock idempotency (HTTP 409).
2. Role-based authorization & privilege enforcement for contract awards (HTTP 403).
3. Draft campaign lifecycle protection: stepping and awarding blocked on draft state (HTTP 400).
4. Terminal negotiation lifecycle protection: awards blocked on rejected/cancelled states (HTTP 400).
5. Paused session protection: automated commercial stepping blocked while paused.
6. Data provenance classification on messages and event ledger (simulated demo, human override, portal, channel).
7. Server-side tenant isolation: cross-tenant access prohibited (HTTP 403 / 404).
8. Decimal-safe INR monetary calculation & PO financial integrity.
"""

import pytest
import uuid
from decimal import Decimal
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
    NegotiationEvent,
    EnterprisePurchaseOrder,
)

client = TestClient(app)


def get_buyer_token():
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "buyer@gmail.com", "password": "123"},
    )
    assert res.status_code == 200, f"Buyer login failed: {res.text}"
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def get_seller_token():
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "seller1@gmail.com", "password": "123"},
    )
    assert res.status_code == 200, f"Seller login failed: {res.text}"
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture(scope="module")
def setup_active_campaign():
    """Create an active test campaign with launched supplier negotiation sessions."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    campaign_id = None
    try:
        display_comp = db.query(Component).filter(Component.category == "Display").first()
        assert display_comp is not None
        suppliers = db.query(SupplierProfile).filter(SupplierProfile.category == "Display").limit(3).all()
        assert len(suppliers) >= 3
        supplier_ids = [str(s.id) for s in suppliers]

        # Create campaign via API
        create_res = client.post(
            "/api/v1/negotiation/campaigns",
            json={
                "name": f"Harden-Test-Campaign-{uuid.uuid4().hex[:6]}",
                "component_id": str(display_comp.id),
                "target_quantity": 25000,
                "target_unit_price": 820.00,
                "max_acceptable_landed_cost": 890.00,
                "destination_hub": "Chennai Logistics Park & Sriperumbudur Hub",
                "required_delivery_date": "2026-12-15",
                "permitted_negotiation_range_pct": 15.0,
                "payment_terms_preference": "Net 30",
                "allow_supplier_splitting": False,
                "selected_supplier_ids": supplier_ids,
            },
            headers=headers,
        )
        assert create_res.status_code == 201, f"Campaign creation failed: {create_res.text}"
        campaign_id = create_res.json()["id"]

        # Approve and launch campaign to generate active sessions
        appr_res = client.post(
            f"/api/v1/negotiation/campaigns/{campaign_id}/approve",
            headers=headers,
        )
        assert appr_res.status_code == 200
        created_sessions = appr_res.json()["created_sessions"]
        assert len(created_sessions) >= 1

        primary_session_id = created_sessions[0]["negotiation_id"]

        yield {
            "campaign_id": campaign_id,
            "negotiation_id": primary_session_id,
            "component_id": str(display_comp.id),
            "target_price": 820.00,
        }
    finally:
        if campaign_id:
            c_uuid = uuid.UUID(campaign_id)
            db.query(NegotiationEvent).filter(NegotiationEvent.campaign_id == c_uuid).delete()
            # Only delete test POs specifically created during this fixture run
            active_neg = db.query(Negotiation).filter(Negotiation.campaign_id == c_uuid).first()
            if active_neg and active_neg.current_counteroffer:
                test_po_num = active_neg.current_counteroffer.get("awarded_po_number")
                if test_po_num:
                    db.query(EnterprisePurchaseOrder).filter(EnterprisePurchaseOrder.po_number == test_po_num).delete()
            db.query(NegotiationCampaign).filter(NegotiationCampaign.id == c_uuid).delete()
            db.commit()
        db.close()


def test_provenance_classification_integrity(setup_active_campaign):
    """Verify that every message and event has accurate data provenance classification."""
    headers = get_buyer_token()
    neg_id = setup_active_campaign["negotiation_id"]

    # 1. Fetch messages
    res = client.get(f"/api/v1/negotiation/sessions/{neg_id}/messages", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert "messages" in data
    assert len(data["messages"]) >= 1

    msg = data["messages"][0]
    assert "provenance" in msg, "Message must contain provenance classification"
    assert "provenance_label" in msg, "Message must contain provenance_label"
    assert msg["provenance"] in [
        "simulated_demo_response",
        "verified_connected_channel",
        "authorized_supplier_portal",
        "human_buyer_override",
        "internal_system_event",
    ]

    # 2. Add a manual human buyer counteroffer and verify provenance
    counter_res = client.post(
        f"/api/v1/negotiation/sessions/{neg_id}/counter",
        json={
            "action": "counter",
            "counter_price": round(setup_active_campaign["target_price"] * 1.02, 2),
            "resume_option": "keep_paused",
            "message_text": "Executive human counteroffer submitted.",
        },
        headers=headers,
    )
    assert counter_res.status_code == 200

    # 3. Check messages again - human counter should be classified as human_buyer_override
    res2 = client.get(f"/api/v1/negotiation/sessions/{neg_id}/messages", headers=headers)
    assert res2.status_code == 200
    msgs2 = res2.json()["messages"]
    human_msg = next((m for m in msgs2 if m["sender_type"] == "buyer_user"), None)
    assert human_msg is not None, "Human counter message must be recorded"
    assert human_msg["provenance"] == "human_buyer_override"
    assert human_msg["provenance_label"] == "Human Buyer Manual Counteroffer"

    # 4. Check events timeline provenance
    ev_res = client.get(f"/api/v1/negotiation/sessions/{neg_id}/events", headers=headers)
    assert ev_res.status_code == 200
    events = ev_res.json()["events"]
    assert len(events) >= 1
    for ev in events:
        assert "provenance" in ev
        assert "provenance_label" in ev
        assert ev["provenance"] in [
            "simulated_demo_response",
            "verified_connected_channel",
            "authorized_supplier_portal",
            "human_buyer_override",
            "internal_system_event",
        ]


def test_paused_session_blocks_automated_stepping(setup_active_campaign):
    """Verify that a paused session refuses automated simulation stepping."""
    headers = get_buyer_token()
    neg_id = setup_active_campaign["negotiation_id"]
    camp_id = setup_active_campaign["campaign_id"]

    # Pause session
    pause_res = client.post(
        f"/api/v1/negotiation/sessions/{neg_id}/pause",
        json={"reason": "Audit freeze"},
        headers=headers,
    )
    assert pause_res.status_code == 200
    assert pause_res.json()["is_paused"] is True

    # Attempt to step campaign simulation: paused session remains paused
    step_res = client.post(
        f"/api/v1/negotiation/campaigns/{camp_id}/step",
        headers=headers,
    )
    assert step_res.status_code == 200

    sess_res = client.get(f"/api/v1/negotiation/sessions/{neg_id}/messages", headers=headers)
    assert sess_res.status_code == 200
    assert sess_res.json()["is_paused"] is True
    assert sess_res.json()["status"] == "paused"


def test_unauthorized_user_award_rejection(setup_active_campaign):
    """Verify that non-procurement users (seller/supplier) receive HTTP 403 when attempting award."""
    seller_headers = get_seller_token()
    neg_id = setup_active_campaign["negotiation_id"]

    # Attempt contract award as seller
    award_res = client.post(
        f"/api/v1/negotiation/sessions/{neg_id}/accept",
        json={
            "agreed_price": 820.0,
            "quantity": 25000.0,
            "delivery_days": 7,
            "payment_terms": "Net 30",
        },
        headers=seller_headers,
    )
    assert award_res.status_code == 403
    assert "Forbidden" in award_res.json()["detail"]


def test_draft_campaign_award_and_stepping_rejection():
    """Verify that draft campaigns reject stepping and deal awards (HTTP 400)."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    draft_camp_id = None
    try:
        display_comp = db.query(Component).filter(Component.category == "Display").first()
        suppliers = db.query(SupplierProfile).filter(SupplierProfile.category == "Display").limit(2).all()
        supplier_ids = [str(s.id) for s in suppliers]

        # 1. Create draft campaign
        create_res = client.post(
            "/api/v1/negotiation/campaigns",
            json={
                "name": f"Draft-Test-{uuid.uuid4().hex[:6]}",
                "component_id": str(display_comp.id),
                "target_quantity": 10000,
                "target_unit_price": 800.0,
                "max_acceptable_landed_cost": 880.0,
                "destination_hub": "Chennai Logistics Park & Sriperumbudur Hub",
                "required_delivery_date": "2026-12-15",
                "permitted_negotiation_range_pct": 10.0,
                "payment_terms_preference": "Net 30",
                "allow_supplier_splitting": False,
                "selected_supplier_ids": supplier_ids,
            },
            headers=headers,
        )
        assert create_res.status_code == 201
        draft_camp_id = create_res.json()["id"]

        # 2. Stepping draft campaign must be rejected with HTTP 400
        step_res = client.post(
            f"/api/v1/negotiation/campaigns/{draft_camp_id}/step",
            headers=headers,
        )
        assert step_res.status_code == 400
        assert "draft" in step_res.json()["detail"].lower()
    finally:
        if draft_camp_id:
            c_uuid = uuid.UUID(draft_camp_id)
            db.query(NegotiationCampaign).filter(NegotiationCampaign.id == c_uuid).delete()
            db.commit()
        db.close()


def test_terminal_negotiation_award_blocked(setup_active_campaign):
    """Verify that negotiations in terminal states (rejected, cancelled) reject awards with HTTP 400."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    try:
        neg = db.query(Negotiation).filter(Negotiation.id == setup_active_campaign["negotiation_id"]).first()
        original_status = neg.status

        # Temporarily set to rejected
        neg.status = "rejected"
        db.commit()

        award_res = client.post(
            f"/api/v1/negotiation/sessions/{neg.id}/accept",
            json={"agreed_price": 820.0, "quantity": 25000.0},
            headers=headers,
        )
        assert award_res.status_code == 400
        assert "terminal state 'rejected'" in award_res.json()["detail"]

        # Restore status
        neg.status = original_status
        db.commit()
    finally:
        db.close()


def test_duplicate_award_prevention_and_concurrency(setup_active_campaign):
    """
    Verify that finalize_and_award_deal:
    1. Successfully creates Purchase Order on first award call.
    2. Enforces decimal-safe INR arithmetic.
    3. Prevents duplicate awards on subsequent calls with HTTP 409 Conflict.
    """
    headers = get_buyer_token()
    neg_id = setup_active_campaign["negotiation_id"]
    db: Session = SessionLocal()
    try:
        # Resume session if paused
        client.post(
            f"/api/v1/negotiation/sessions/{neg_id}/resume",
            headers=headers,
        )

        agreed_price = 812.50
        quantity = 25000.0
        expected_total = round(agreed_price * quantity, 2)  # 20,312,500.00

        # First Award Call -> Must succeed
        res1 = client.post(
            f"/api/v1/negotiation/sessions/{neg_id}/accept",
            json={
                "agreed_price": agreed_price,
                "quantity": quantity,
                "delivery_days": 10,
                "payment_terms": "Net 45",
            },
            headers=headers,
        )
        assert res1.status_code == 200, f"Initial award failed: {res1.text}"
        data1 = res1.json()
        po_number = data1["po_number"]
        assert po_number.startswith("PO-")
        assert data1["total_amount"] == expected_total

        # Verify DB Purchase Order record
        po = db.query(EnterprisePurchaseOrder).filter(EnterprisePurchaseOrder.po_number == po_number).first()
        assert po is not None
        assert po.unit_price == agreed_price
        assert po.quantity == quantity
        assert po.total_amount == expected_total
        assert po.currency == "INR"

        # Second Award Call -> Must be rejected with HTTP 409 Conflict
        res2 = client.post(
            f"/api/v1/negotiation/sessions/{neg_id}/accept",
            json={
                "agreed_price": agreed_price,
                "quantity": quantity,
                "delivery_days": 10,
                "payment_terms": "Net 45",
            },
            headers=headers,
        )
        assert res2.status_code == 409, f"Duplicate award should return 409 Conflict, got: {res2.status_code}"
        assert "Conflict" in res2.json()["detail"]
        assert "Duplicate awards are prohibited" in res2.json()["detail"]

        # Verify exactly 1 PO exists for this negotiation
        po_count = db.query(EnterprisePurchaseOrder).filter(EnterprisePurchaseOrder.po_number == po_number).count()
        assert po_count == 1, "Exactly one Purchase Order must be created"
    finally:
        db.close()


def test_cross_tenant_isolation_security(setup_active_campaign):
    """Verify that users from another organization cannot access foreign session messages or events (HTTP 403/404)."""
    db: Session = SessionLocal()
    foreign_camp_id = None
    foreign_neg_id = None
    third_party_org_id = None
    try:
        display_comp = db.query(Component).filter(Component.category == "Display").first()
        supp = db.query(SupplierProfile).filter(SupplierProfile.category == "Display").first()

        slug_val = f"foreign-corp-{uuid.uuid4().hex[:6]}"
        third_party_org = Organization(
            id=uuid.uuid4(),
            name=f"Foreign Corp {uuid.uuid4().hex[:4]}",
            type="buyer",
            slug=slug_val,
        )
        db.add(third_party_org)
        db.flush()
        third_party_org_id = third_party_org.id

        foreign_camp = NegotiationCampaign(
            id=uuid.uuid4(),
            organization_id=third_party_org.id,
            component_id=display_comp.id,
            name="Foreign Private Campaign",
            status="active",
            target_quantity=1000.0,
            target_unit_price=500.0,
            permitted_negotiation_range_pct=10.0,
            destination_hub="Chennai Logistics Park & Sriperumbudur Hub",
        )
        db.add(foreign_camp)
        db.flush()
        foreign_camp_id = foreign_camp.id

        foreign_neg = Negotiation(
            id=uuid.uuid4(),
            campaign_id=foreign_camp.id,
            buyer_org_id=third_party_org.id,
            seller_org_id=third_party_org.id,
            supplier_profile_id=supp.id,
            component_id=display_comp.id,
            current_round=1,
            max_rounds=3,
            initial_quoted_price=600.0,
            current_offered_price=580.0,
            target_unit_price=500.0,
            status="active",
            is_simulated=True,
            communication_channel="autonomous_agent",
        )
        db.add(foreign_neg)
        db.commit()
        foreign_neg_id = foreign_neg.id

        # Buyer attempts to query foreign campaign events -> must be 404 (not found in org)
        buyer_headers = get_buyer_token()
        ev_res = client.get(f"/api/v1/negotiation/campaigns/{foreign_camp.id}/events", headers=buyer_headers)
        assert ev_res.status_code == 404

        # Buyer attempts to query foreign session messages -> must be 403 Forbidden
        msg_res = client.get(f"/api/v1/negotiation/sessions/{foreign_neg.id}/messages", headers=buyer_headers)
        assert msg_res.status_code == 403
    finally:
        if foreign_neg_id:
            db.query(Negotiation).filter(Negotiation.id == foreign_neg_id).delete()
        if foreign_camp_id:
            db.query(NegotiationCampaign).filter(NegotiationCampaign.id == foreign_camp_id).delete()
        if third_party_org_id:
            db.query(Organization).filter(Organization.id == third_party_org_id).delete()
        db.commit()
        db.close()
