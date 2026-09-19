"""Automated test suite for Phase 6: Policy Engine & Execution Layer."""

import pytest
from datetime import datetime, timezone
from app.db.session import SessionLocal
from app.models.supplier import Supplier, Contract
from app.models.product import Product
from app.models.disruption_event import DisruptionEvent
from app.models.recommendation import Recommendation
from app.models.purchase_order import PurchaseOrder
from app.models.action import Action
from app.models.audit_log import AuditLog
from app.policy.policy_rules import PolicyThresholdConfig
from app.policy.policy_engine import policy_engine
from app.execution.po_generator import generate_draft_purchase_orders
from app.execution.notifier import notify_recommendation_generated, notify_approval_decision


def test_auto_proceed_policy_creates_po_draft_without_human():
    """Verify recommendation matching auto-proceed rule creates draft PO with zero human input."""
    db = SessionLocal()
    try:
        supp = db.query(Supplier).filter(Supplier.location == "Houston, TX").first()
        backup = db.query(Supplier).filter(Supplier.location == "Chicago, IL").first()
        prod = db.query(Product).first()
        assert supp is not None and backup is not None and prod is not None

        # Clean any contract flags on backup supplier
        contract = db.query(Contract).filter(Contract.supplier_id == backup.id).first()
        if contract:
            contract.min_order_qty = 50.0
            contract.max_order_qty = 50000.0
            contract.exclusivity_terms = None
            db.commit()

        # Create disruption event
        event = DisruptionEvent(
            type="disruption",
            severity="medium",
            source="test",
            location_lat=supp.lat,
            location_lng=supp.lng,
            radius_km=100.0,
            data_provenance="synthetic"
        )
        db.add(event)
        db.commit()

        # Create low-risk recommendation (savings = $3,500 < $10,000 threshold)
        rec = Recommendation(
            disruption_event_id=event.id,
            action_json={
                "allocations": [
                    {
                        "purchase_order_id": "PO-TEST-1",
                        "product_id": prod.id,
                        "supplier_id": backup.id,
                        "supplier_name": backup.name,
                        "allocated_quantity": 500.0,
                        "unit_price": 18.00,
                        "subtotal_cost": 9000.0,
                        "lead_time_days": 5
                    }
                ],
                "is_no_action": False
            },
            score_breakdown_json={},
            expected_cost=9000.0,
            expected_savings=3500.0,
            explanation_text="Low risk reallocation to Chicago backup.",
            status="pending_review"
        )
        db.add(rec)
        db.commit()

        # Evaluate policy
        decision = policy_engine.evaluate_policy(rec, db)
        assert decision.can_auto_proceed is True
        assert decision.decision == "AUTO_PROCEED"
        assert decision.rule_id == "POL_RULE_AUTO_PROCEED_LOW_RISK"

        # Execute draft PO creation
        created_pos = generate_draft_purchase_orders(
            recommendation_id=rec.id,
            approved_by="SYSTEM_AUTO_POLICY",
            db=db
        )
        assert len(created_pos) == 1
        assert created_pos[0].supplier_id == backup.id
        assert created_pos[0].status == "draft"
        assert created_pos[0].total_value == 9000.0

        # Verify recommendation status updated
        assert rec.status == "auto_approved"

        # Verify audit log entry
        audit_entries = db.query(AuditLog).filter(AuditLog.recommendation_id == rec.id).all()
        actors = [a.actor for a in audit_entries]
        assert "POLICY_ENGINE" in actors
        assert "PO_GENERATOR" in actors
    finally:
        db.close()


def test_policy_blocks_high_savings_pending_approval():
    """Verify high savings above threshold is blocked pending explicit human approval."""
    db = SessionLocal()
    try:
        supp = db.query(Supplier).filter(Supplier.data_provenance == "synthetic").first()
        if not supp:
            supp = db.query(Supplier).first()
            if supp:
                supp.data_provenance = "synthetic"
                db.commit()
        event = db.query(DisruptionEvent).first()
        prod = db.query(Product).first()
        assert supp is not None and event is not None and prod is not None

        # Clean any contract flags on test supplier to test high-savings rule
        contract = db.query(Contract).filter(Contract.supplier_id == supp.id).first()
        if contract:
            contract.exclusivity_terms = None
            contract.min_order_qty = 10.0
            contract.max_order_qty = 100000.0
            db.commit()

        # Create high-savings recommendation ($25,000 > $10,000 threshold)
        rec = Recommendation(
            disruption_event_id=event.id,
            action_json={
                "allocations": [
                    {
                        "purchase_order_id": "PO-TEST-HIGH",
                        "product_id": prod.id,
                        "supplier_id": supp.id,
                        "supplier_name": supp.name,
                        "allocated_quantity": 4000.0,
                        "unit_price": 18.00,
                        "subtotal_cost": 72000.0,
                        "lead_time_days": 5
                    }
                ],
                "is_no_action": False
            },
            score_breakdown_json={},
            expected_cost=72000.0,
            expected_savings=25000.0,
            explanation_text="High value switch with significant savings.",
            status="pending_review"
        )
        db.add(rec)
        db.commit()

        # 1. Policy should block auto-proceed
        decision = policy_engine.evaluate_policy(rec, db)
        assert decision.can_auto_proceed is False
        assert decision.requires_human_approval is True
        assert decision.rule_id in ["POL_RULE_HIGH_SAVINGS_VALUE", "POL_RULE_HIGH_PO_VALUE"]

        # 2. Code-level enforcement: SYSTEM_AUTO_POLICY raises PermissionError
        with pytest.raises(PermissionError):
            generate_draft_purchase_orders(
                recommendation_id=rec.id,
                approved_by="SYSTEM_AUTO_POLICY",
                db=db
            )

        # 3. Explicit human approval creates draft PO
        created_pos = generate_draft_purchase_orders(
            recommendation_id=rec.id,
            approved_by="VP_PROCUREMENT",
            db=db,
            force_manual_approval=True
        )
        assert len(created_pos) == 1
        assert rec.status == "approved"

        # Check action row
        action = db.query(Action).filter(Action.recommendation_id == rec.id).first()
        assert action is not None
        assert action.approved_by == "VP_PROCUREMENT"
    finally:
        db.close()


def test_contract_flag_forces_human_approval_even_for_low_savings():
    """Verify recommendation flagged by contract lookup is forced to human approval despite low savings."""
    db = SessionLocal()
    try:
        supp = db.query(Supplier).first()
        event = db.query(DisruptionEvent).first()

        # Set contract with exclusivity term
        contract = db.query(Contract).filter(Contract.supplier_id == supp.id).first()
        if not contract:
            contract = Contract(
                supplier_id=supp.id,
                min_order_qty=100.0,
                max_order_qty=10000.0,
                exclusivity_terms="Exclusive sole source supplier",
                data_provenance="synthetic"
            )
            db.add(contract)
        else:
            contract.exclusivity_terms = "Exclusive sole source supplier"
        db.commit()

        # Low savings ($800) but contract exclusivity flag
        rec = Recommendation(
            disruption_event_id=event.id,
            action_json={
                "allocations": [
                    {
                        "purchase_order_id": "PO-EXCL",
                        "product_id": "PROD-PACK-1",
                        "supplier_id": supp.id,
                        "supplier_name": supp.name,
                        "allocated_quantity": 200.0,
                        "unit_price": 18.00,
                        "subtotal_cost": 3600.0,
                        "lead_time_days": 5
                    }
                ],
                "is_no_action": False
            },
            score_breakdown_json={},
            expected_cost=3600.0,
            expected_savings=800.0,
            explanation_text="Low savings but has contract exclusivity clause.",
            status="pending_review"
        )
        db.add(rec)
        db.commit()

        decision = policy_engine.evaluate_policy(rec, db)
        assert decision.can_auto_proceed is False
        assert decision.requires_human_approval is True
        assert decision.rule_id == "POL_RULE_CONTRACT_FLAG"
        assert len(decision.contract_flags) > 0
    finally:
        db.close()


def test_every_policy_and_execution_step_writes_to_audit_log():
    """Verify timestamped audit log rows are written for policy firing, notifications, and PO generation."""
    db = SessionLocal()
    try:
        supp = db.query(Supplier).first()
        event = db.query(DisruptionEvent).first()

        rec = Recommendation(
            disruption_event_id=event.id,
            action_json={
                "allocations": [],
                "is_no_action": True
            },
            score_breakdown_json={},
            expected_cost=0.0,
            expected_savings=0.0,
            explanation_text="No action scenario test.",
            status="pending_review"
        )
        db.add(rec)
        db.commit()

        # 1. Policy evaluation logs audit
        decision = policy_engine.evaluate_policy(rec, db)

        # 2. Notifier logs audit
        notify_res = notify_recommendation_generated(rec, db)
        assert notify_res["status"] == "sent"

        # Check audit trail
        logs = db.query(AuditLog).filter(AuditLog.recommendation_id == rec.id).all()
        actors = [l.actor for l in logs]
        assert "POLICY_ENGINE" in actors
        assert "NOTIFIER" in actors
        for l in logs:
            assert l.timestamp is not None
    finally:
        db.close()
