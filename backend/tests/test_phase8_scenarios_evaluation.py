"""Automated test suite for Phase 8: Multi-Scenario Pipeline, Feedback Loop, and Evaluation Metrics."""

import pytest
from app.db.session import SessionLocal
from app.models.supplier import Supplier
from app.models.disruption_event import DisruptionEvent
from app.models.recommendation import Recommendation
from app.models.purchase_order import PurchaseOrder
from app.models.audit_log import AuditLog
from app.agents.supervisor_agent import supervisor_agent
from app.feedback.feedback_loop import record_order_delivery_outcome
from evaluation.evaluate_metrics import (
    run_extraction_accuracy_evaluation,
    run_consistency_evaluation,
    run_constraint_satisfaction_audit,
    run_time_to_decision_benchmarking,
)


def test_four_scenarios_execute_through_identical_pipeline():
    """Verify disruption, price shock, shipment delay, and demand surge execute through the identical 4-agent pipeline."""
    db = SessionLocal()
    try:
        supp = db.query(Supplier).first()
        assert supp is not None

        scenarios = ["disruption", "price_shock", "shipment_delay", "demand_surge"]
        recs = []

        for scen in scenarios:
            event = DisruptionEvent(
                type=scen,
                severity="high" if scen in ["disruption", "price_shock"] else "medium",
                source=f"test_{scen}",
                location_lat=supp.lat,
                location_lng=supp.lng,
                radius_km=100.0,
                raw_payload_json={"test_scenario": scen, "supplier_id": supp.id},
                data_provenance="synthetic"
            )
            db.add(event)
            db.commit()

            # Execute pipeline
            rec = supervisor_agent.run_pipeline(event.id, db=db)
            assert rec is not None
            assert rec.disruption_event_id == event.id
            assert rec.status == "pending_review"
            assert "allocations" in rec.action_json
            assert len(rec.explanation_text) > 0
            recs.append(rec)

        assert len(recs) == 4
    finally:
        db.close()


def test_feedback_loop_updates_supplier_reliability():
    """Verify recording PO delivery outcome recalculates supplier reliability and writes audit entry."""
    db = SessionLocal()
    try:
        supp = db.query(Supplier).first()
        assert supp is not None
        initial_reliability = supp.reliability_score

        # Create test purchase order
        po = PurchaseOrder(
            supplier_id=supp.id,
            status="placed",
            total_value=5000.0,
            data_provenance="synthetic"
        )
        db.add(po)
        db.commit()

        # Record positive delivery outcome
        outcome = record_order_delivery_outcome(
            po_id=po.id,
            delivered_on_time=True,
            delivered_at_quoted_price=True,
            quality_passed=True,
            db=db,
            alpha=0.20
        )

        assert outcome["supplier_id"] == supp.id
        assert outcome["cycle_performance_score"] == 1.0
        assert outcome["data_provenance"] == "simulated"
        assert outcome["updated_reliability_score"] >= initial_reliability

        # Verify audit log
        audit = db.query(AuditLog).filter(AuditLog.actor == "RECEIVING_INSPECTION").first()
        assert audit is not None
        assert "FEEDBACK LOOP" in audit.description
    finally:
        db.close()


def test_evaluation_metrics_benchmarks():
    """Verify quantitative evaluation metrics meet acceptance criteria."""
    # 1. Extraction accuracy >= 80%
    extraction = run_extraction_accuracy_evaluation()
    assert extraction["sample_size"] == 25
    assert extraction["price_extraction_accuracy_pct"] >= 85.0
    assert extraction["lead_time_accuracy_pct"] >= 90.0

    # 2. Consistency: 0.0 variance across iterations
    consistency = run_consistency_evaluation(iterations=5)
    assert consistency["is_100_pct_consistent"] is True
    assert consistency["score_variance_std"] == 0.0

    # 3. Constraint satisfaction: 100% boundary check
    constraints = run_constraint_satisfaction_audit()
    assert constraints["constraint_satisfaction_rate_pct"] == 100.0
    assert constraints["capacity_violations"] == 0

    # 4. Latency benchmarking
    timing = run_time_to_decision_benchmarking()
    assert timing["average_latency_ms"] < 500.0  # sub-second response
