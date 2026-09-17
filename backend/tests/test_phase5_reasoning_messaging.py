"""Automated test suite for Phase 5: Reasoning Agent, Messaging & Contract Lookup."""

import pytest
from app.db.session import SessionLocal
from app.models.supplier import Supplier, Contract
from app.models.disruption_event import DisruptionEvent
from app.models.recommendation import Recommendation
from app.models.audit_log import RFQMessage
from app.messaging.rfq_generator import generate_rfq_fallback
from app.messaging.whatsapp_client import send_whatsapp_rfq
from app.messaging.email_client import send_email_rfq
from app.messaging.reply_parser import parse_supplier_reply_regex, parse_supplier_reply
from app.policy_lookup.contract_lookup import check_contract_compliance
from app.agents.reasoning_agent import reasoning_agent


def test_rfq_drafting_length_and_content():
    """Verify RFQ generator drafts concise (<60 words) request with correct supplier and item details."""
    text = generate_rfq_fallback(
        supplier_name="Midwest Pulp & Box",
        item_name="Heavy-Duty Corrugated Boxes",
        quantity=3500.0,
        required_lead_time_days=5
    )
    words = text.split()
    assert len(words) < 60, f"RFQ message too long ({len(words)} words)"
    assert "Midwest Pulp & Box" in text
    assert "3,500" in text
    assert "5 days" in text


def test_whatsapp_and_email_rfq_dispatch_logging():
    """Verify RFQ dispatch sends and records a row in rfq_messages with data_provenance."""
    db = SessionLocal()
    try:
        supp = db.query(Supplier).first()
        event = db.query(DisruptionEvent).first()
        rec = db.query(Recommendation).first()
        assert supp is not None and rec is not None

        # 1. WhatsApp Dispatch
        wa_res = send_whatsapp_rfq(
            recommendation_id=rec.id,
            supplier_id=supp.id,
            to_phone="+15550192834",
            message_text="Urgent quote request for 2,000 units of corrugated boxes.",
            data_provenance="real"
        )
        assert wa_res["status"] == "success"
        assert wa_res["channel"] == "whatsapp"

        # Verify DB entry
        rfq_db = db.query(RFQMessage).filter(RFQMessage.id == wa_res["rfq_id"]).first()
        assert rfq_db is not None
        assert rfq_db.supplier_id == supp.id
        assert rfq_db.data_provenance == "real"

        # 2. Email Dispatch
        email_res = send_email_rfq(
            recommendation_id=rec.id,
            supplier_id=supp.id,
            to_email="sales@supplier.example.com",
            subject="Urgent RFQ",
            message_text="Urgent quote request email.",
            data_provenance="real"
        )
        assert email_res["status"] == "success"
        assert email_res["channel"] == "email"
    finally:
        db.close()


def test_supplier_reply_parsing_high_confidence():
    """Verify extraction of price, lead time, and conditions from realistic vendor reply."""
    sample_reply = (
        "Hello Team, thanks for reaching out. We can supply this order at $18.25/box "
        "with delivery in 5 business days. Terms are Net 30, FOB shipping point."
    )
    parsed = parse_supplier_reply_regex(sample_reply)

    assert parsed["price_per_unit"] == 18.25
    assert parsed["lead_time_days"] == 5
    assert parsed["currency"] == "USD"
    assert "Net 30" in parsed["conditions"]
    assert parsed["confidence"] >= 0.75
    assert parsed["requires_manual_review"] is False


def test_supplier_reply_parsing_low_confidence_gating():
    """Verify ambiguous or incomplete supplier reply is flagged for manual review."""
    ambiguous_reply = "We might be able to help next month, give us a call to discuss."
    parsed = parse_supplier_reply_regex(ambiguous_reply)

    # Missing price and lead time -> Confidence below 0.75 threshold
    assert parsed["confidence"] < 0.75
    assert parsed["requires_manual_review"] is True


def test_reasoning_agent_grounded_explanation():
    """Verify explanation text strictly cites supplied numbers."""
    monitoring_dummy = {"value_at_risk_usd": 45000.0}
    sourcing_dummy = {
        "is_no_action": False,
        "expected_savings": 6250.0,
        "allocations": [
            {
                "supplier_name": "Midwest Pulp & Box",
                "unit_price": 17.50,
                "lead_time_days": 4
            }
        ]
    }
    explanation = reasoning_agent.synthesize_explanation_fallback(monitoring_dummy, sourcing_dummy)
    words = explanation.split()
    assert len(words) < 40
    assert "Midwest Pulp & Box" in explanation
    assert "$17.50" in explanation
    assert "4d lead time" in explanation or "4 days" in explanation
    assert "$6,250.00" in explanation


def test_contract_compliance_lookup_moq_and_max_cap():
    """Verify keyword/field contract lookup catches MOQ and capacity violations."""
    db = SessionLocal()
    try:
        supp = db.query(Supplier).first()
        assert supp is not None

        # Create explicit contract with min 500 and max 5000
        contract = db.query(Contract).filter(Contract.supplier_id == supp.id).first()
        if not contract:
            contract = Contract(
                supplier_id=supp.id,
                min_order_qty=500.0,
                max_order_qty=5000.0,
                exclusivity_terms="Exclusive distributor in Texas corridor",
                data_provenance="synthetic"
            )
            db.add(contract)
            db.commit()
        else:
            contract.min_order_qty = 500.0
            contract.max_order_qty = 5000.0
            contract.exclusivity_terms = "Exclusive distributor in Texas corridor"
            db.commit()

        # 1. Below MOQ (e.g. 200 units)
        check_low = check_contract_compliance(supp.id, allocated_quantity=200.0, db=db)
        assert check_low["is_compliant"] is False
        assert check_low["requires_human_override"] is True
        assert any("below contract MOQ" in v for v in check_low["violations"])

        # 2. Exceeds Max Cap (e.g. 8000 units)
        check_high = check_contract_compliance(supp.id, allocated_quantity=8000.0, db=db)
        assert check_high["is_compliant"] is False
        assert any("exceeds contract Max Order Cap" in v for v in check_high["violations"])

        # 3. Valid quantity (e.g. 2000 units)
        check_valid = check_contract_compliance(supp.id, allocated_quantity=2000.0, db=db)
        # Exclusivity clause is present so it flags for human review
        assert check_valid["has_exclusivity_flag"] is True
    finally:
        db.close()
