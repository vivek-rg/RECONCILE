"""Automated test suite for Phase 3: Intelligence Layer (Deterministic Risk, Impact, and Anomaly Detection)."""

import pytest
from app.db.session import SessionLocal
from app.models.supplier import Supplier, SupplierProduct
from app.models.purchase_order import PurchaseOrder
from app.models.disruption_event import DisruptionEvent
from app.intelligence.risk_engine import compute_compound_risk_score, evaluate_event_risk
from app.intelligence.impact_analysis import analyze_disruption_impact
from app.intelligence.anomaly_check import compute_z_score, check_supplier_product_anomaly


def test_z_score_price_anomaly_trigger():
    """Verify that a price +25% or more outside historical distribution triggers an anomaly flag."""
    history = [20.0, 20.5, 19.8, 20.2, 20.0]  # Mean ~20.1, std ~0.26
    
    # 1. Normal quote within band (e.g. 20.40)
    normal_eval = compute_z_score(20.40, history)
    assert normal_eval["is_anomaly"] is False
    assert abs(normal_eval["pct_deviation"]) < 5.0

    # 2. Outlier quote +28% hike (e.g. 25.80)
    spike_eval = compute_z_score(25.80, history)
    assert spike_eval["is_anomaly"] is True
    assert spike_eval["z_score"] > 2.0
    assert spike_eval["pct_deviation"] > 25.0


def test_supplier_anomaly_check_via_db():
    """Test check_supplier_product_anomaly against seeded database records."""
    db = SessionLocal()
    try:
        sp = db.query(SupplierProduct).first()
        assert sp is not None

        # Test normal quote
        res_normal = check_supplier_product_anomaly(
            supplier_id=sp.supplier_id,
            product_id=sp.product_id,
            new_price=sp.price * 1.02,
            new_lead_time_days=sp.lead_time_days,
            db=db
        )
        assert res_normal["is_overall_anomaly"] is False

        # Test +35% price shock
        res_shock = check_supplier_product_anomaly(
            supplier_id=sp.supplier_id,
            product_id=sp.product_id,
            new_price=sp.price * 1.35,
            new_lead_time_days=sp.lead_time_days + 15,
            db=db
        )
        assert res_shock["is_overall_anomaly"] is True
        assert res_shock["price_analysis"]["is_anomaly"] is True
    finally:
        db.close()


def test_impact_analysis_var_summation():
    """Verify impact analysis correctly sums Value-at-Risk across affected purchase orders."""
    db = SessionLocal()
    try:
        # Find primary Houston supplier who has active POs
        houston_supp = db.query(Supplier).filter(Supplier.location == "Houston, TX").first()
        assert houston_supp is not None

        open_pos = db.query(PurchaseOrder).filter(
            PurchaseOrder.supplier_id == houston_supp.id,
            PurchaseOrder.status.in_(["placed", "in_transit", "confirmed"])
        ).all()
        expected_var = sum(po.total_value for po in open_pos)
        assert expected_var > 0

        # Create a test disruption event over Houston
        event = DisruptionEvent(
            type="disruption",
            severity="high",
            source="test",
            location_lat=houston_supp.lat,
            location_lng=houston_supp.lng,
            radius_km=100.0,
            data_provenance="synthetic"
        )
        db.add(event)
        db.commit()

        # Run impact analysis
        impact = analyze_disruption_impact(event.id, db)
        assert impact["affected_orders_count"] == len(open_pos)
        assert abs(impact["value_at_risk_usd"] - round(expected_var, 2)) < 0.01
        assert impact["priority_score"] > 0
    finally:
        db.close()


def test_compound_risk_colocation_and_concentration():
    """Verify risk engine assigns higher score when multiple suppliers share one disruption zone."""
    # Scenario A: Single isolated supplier with 10% concentration
    single_risk = compute_compound_risk_score(
        severity="high",
        affected_suppliers_count=1,
        concentration_ratio=0.10,
        historic_reliability=0.95
    )

    # Scenario B: 3 co-located suppliers with 40% concentration (same severity)
    cluster_risk = compute_compound_risk_score(
        severity="high",
        affected_suppliers_count=3,
        concentration_ratio=0.40,
        historic_reliability=0.95
    )

    assert cluster_risk["compound_risk_score"] > single_risk["compound_risk_score"]
    assert cluster_risk["colocation_multiplier"] > single_risk["colocation_multiplier"]
    assert cluster_risk["concentration_multiplier"] > single_risk["concentration_multiplier"]


def test_event_prioritization_ranking():
    """Verify priority formula ranks high-value, near-term disruption above low-value, distant one."""
    db = SessionLocal()
    try:
        # Event 1: High severity, near-term (runway = 3 days), high VaR
        houston_supp = db.query(Supplier).filter(Supplier.location == "Houston, TX").first()
        ev_urgent = DisruptionEvent(
            type="disruption",
            severity="critical",
            source="test",
            location_lat=houston_supp.lat,
            location_lng=houston_supp.lng,
            radius_km=100.0,
            data_provenance="synthetic"
        )
        db.add(ev_urgent)
        db.commit()

        # Event 2: Low severity, distant location (no open POs)
        ev_low = DisruptionEvent(
            type="disruption",
            severity="low",
            source="test",
            location_lat=47.6062, # Seattle
            location_lng=-122.3321,
            radius_km=20.0,
            data_provenance="synthetic"
        )
        db.add(ev_low)
        db.commit()

        impact_urgent = analyze_disruption_impact(ev_urgent.id, db)
        impact_low = analyze_disruption_impact(ev_low.id, db)

        assert impact_urgent["priority_score"] > impact_low["priority_score"]
    finally:
        db.close()
