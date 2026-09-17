"""Automated test suite for Phase 4: Google OR-Tools MILP Optimization and 4-Agent Pipeline."""

import pytest
from app.db.session import SessionLocal
from app.models.supplier import Supplier, SupplierProduct
from app.models.purchase_order import PurchaseOrder
from app.models.disruption_event import DisruptionEvent
from app.models.recommendation import Recommendation
from app.models.audit_log import AuditLog
from app.optimization.mcda_scoring import score_supplier_candidate
from app.optimization.constraints import filter_qualified_suppliers
from app.optimization.sourcing_optimizer import solve_constrained_sourcing
from app.agents.supervisor_agent import supervisor_agent


def test_mcda_scoring_formula():
    """Verify deterministic MCDA weighted composite scoring."""
    score = score_supplier_candidate(
        price=18.0,
        min_price=15.0,
        max_price=25.0,
        lead_time_days=4,
        min_lead_time=3,
        max_lead_time=14,
        reliability_score=0.98,
        distance_km=250.0,
        min_distance_km=50.0,
        max_distance_km=1500.0
    )
    assert 0.0 <= score["composite_score"] <= 100.0
    assert score["reliability_score"] == 98.0
    assert score["price_score"] == 70.0  # 100 * (1 - (18-15)/10) = 70.0


def test_ortools_price_shock_minimum_cost_hand_calculation():
    """Verify OR-Tools returns mathematically correct minimum-cost allocation for price shock."""
    # Order: 2000 units, baseline price = $22.00 (Total baseline = $44,000)
    demand = [{"po_id": "PO-TEST-1", "product_id": "PROD-1", "quantity": 2000.0, "baseline_unit_price": 22.00}]

    # Candidates:
    # Supplier A: $18.00/unit, Capacity 1500 units (insufficient alone), MOQ 100, Switch cost $0
    # Supplier B: $19.00/unit, Capacity 3000 units, MOQ 100, Switch cost $0
    # Supplier C: $24.00/unit (expensive)
    candidates = [
        {
            "supplier_id": "SUP-A",
            "name": "Supplier A",
            "location": "Dallas, TX",
            "reliability_score": 0.98,
            "is_existing_partner": True,
            "matched_product": {"price": 18.00, "lead_time_days": 4, "capacity": 1500.0, "min_order_qty": 100.0}
        },
        {
            "supplier_id": "SUP-B",
            "name": "Supplier B",
            "location": "Chicago, IL",
            "reliability_score": 0.96,
            "is_existing_partner": True,
            "matched_product": {"price": 19.00, "lead_time_days": 6, "capacity": 3000.0, "min_order_qty": 100.0}
        },
        {
            "supplier_id": "SUP-C",
            "name": "Supplier C",
            "location": "Atlanta, GA",
            "reliability_score": 0.95,
            "is_existing_partner": True,
            "matched_product": {"price": 24.00, "lead_time_days": 5, "capacity": 5000.0, "min_order_qty": 100.0}
        },
    ]

    result = solve_constrained_sourcing(
        demand_orders=demand,
        candidate_suppliers=candidates,
        switching_cost_per_new_supplier=0.0,
        risk_penalty_weight=0.0  # pure price test
    )

    assert result["status"] == "optimal"
    # Optimal mathematically: 1500 units to Supplier A ($18) + 500 units to Supplier B ($19)
    # Total cost = 1500*18 + 500*19 = 27000 + 9500 = $36,500
    # Baseline = $44,000 -> Expected Savings = $7,500
    assert abs(result["total_cost"] - 36500.0) < 0.01
    assert abs(result["expected_savings"] - 7500.0) < 0.01

    alloc_a = next(a for a in result["allocations"] if a["supplier_id"] == "SUP-A")
    alloc_b = next(a for a in result["allocations"] if a["supplier_id"] == "SUP-B")
    assert alloc_a["allocated_quantity"] == 1500.0
    assert alloc_b["allocated_quantity"] == 500.0


def test_ortools_multi_po_competing_capacity_constraints():
    """Verify optimizer allocates multiple simultaneously affected POs without exceeding backup supplier capacity."""
    demand = [
        {"po_id": "PO-101", "product_id": "PROD-1", "quantity": 1800.0, "baseline_unit_price": 25.00},
        {"po_id": "PO-102", "product_id": "PROD-1", "quantity": 1200.0, "baseline_unit_price": 25.00},
    ]  # Total demand = 3000 units

    candidates = [
        {
            "supplier_id": "SUP-BACKUP-1",
            "name": "Backup 1 (Limited Capacity)",
            "location": "Denver, CO",
            "reliability_score": 0.98,
            "is_existing_partner": True,
            "matched_product": {"price": 19.50, "lead_time_days": 5, "capacity": 2000.0, "min_order_qty": 100.0}
        },
        {
            "supplier_id": "SUP-BACKUP-2",
            "name": "Backup 2",
            "location": "Phoenix, AZ",
            "reliability_score": 0.95,
            "is_existing_partner": True,
            "matched_product": {"price": 21.00, "lead_time_days": 6, "capacity": 2000.0, "min_order_qty": 100.0}
        },
    ]

    result = solve_constrained_sourcing(demand_orders=demand, candidate_suppliers=candidates)
    assert result["status"] in ["optimal", "feasible"]

    # Verify no supplier received more than their capacity (2000 units each)
    supp1_total = sum(a["allocated_quantity"] for a in result["allocations"] if a["supplier_id"] == "SUP-BACKUP-1")
    supp2_total = sum(a["allocated_quantity"] for a in result["allocations"] if a["supplier_id"] == "SUP-BACKUP-2")

    assert supp1_total <= 2000.0
    assert supp2_total <= 2000.0
    assert abs((supp1_total + supp2_total) - 3000.0) < 0.01


def test_geographic_blast_radius_exclusion():
    """Verify Sourcing Agent candidate filter excludes backup suppliers inside the disruption zone."""
    houston_epicenter = {"lat": 29.7604, "lng": -95.3698}  # Houston
    disruption_radius = 120.0  # 120 km

    candidates = [
        {"name": "Pasadena Supplier (Inside 25km)", "lat": 29.6911, "lng": -95.2091, "status": "active", "products": [{"product_id": "P1", "lead_time_days": 5}]},
        {"name": "Chicago Supplier (Outside 1500km)", "lat": 41.8781, "lng": -87.6298, "status": "active", "products": [{"product_id": "P1", "lead_time_days": 6}]},
        {"name": "Dallas Supplier (Outside 360km)", "lat": 32.7767, "lng": -96.7970, "status": "active", "products": [{"product_id": "P1", "lead_time_days": 4}]},
    ]

    filtered = filter_qualified_suppliers(
        candidate_suppliers=candidates,
        disrupted_location=houston_epicenter,
        disruption_radius_km=disruption_radius,
        required_product_id="P1"
    )

    names = [c["name"] for c in filtered]
    assert "Pasadena Supplier (Inside 25km)" not in names
    assert "Chicago Supplier (Outside 1500km)" in names
    assert "Dallas Supplier (Outside 360km)" in names


def test_no_action_when_switching_cost_exceeds_savings():
    """Verify optimizer returns 'no action' when switching costs exceed expected savings."""
    # Order: 100 units at $20 = $2,000 baseline
    demand = [{"po_id": "PO-TINY", "product_id": "PROD-1", "quantity": 100.0, "baseline_unit_price": 20.00}]

    # Alternative is $19.50 (saves $50), but switching cost is $400 -> Net loss of $350
    candidates = [
        {
            "supplier_id": "SUP-NEW",
            "name": "New Unvetted Supplier",
            "location": "Boston, MA",
            "reliability_score": 0.90,
            "is_existing_partner": False,
            "matched_product": {"price": 19.50, "lead_time_days": 5, "capacity": 1000.0, "min_order_qty": 50.0}
        }
    ]

    result = solve_constrained_sourcing(
        demand_orders=demand,
        candidate_suppliers=candidates,
        switching_cost_per_new_supplier=400.0,
        risk_penalty_weight=0.0
    )

    # Cost = 100*19.50 + 400 = 2350 > 2000 -> is_no_action is True
    assert result["is_no_action"] is True
    assert result["expected_savings"] < 0


def test_four_agent_pipeline_end_to_end():
    """Verify the 4-agent pipeline (Supervisor -> Monitoring -> Sourcing -> Reasoning) executes end-to-end."""
    db = SessionLocal()
    try:
        houston_supp = db.query(Supplier).filter(Supplier.location == "Houston, TX").first()
        assert houston_supp is not None

        # Create disruption event
        event = DisruptionEvent(
            type="disruption",
            severity="critical",
            source="open_meteo",
            location_lat=houston_supp.lat,
            location_lng=houston_supp.lng,
            radius_km=120.0,
            raw_payload_json={"storm_name": "Tropical Cyclone Delta"},
            data_provenance="synthetic"
        )
        db.add(event)
        db.commit()

        # Run pipeline
        rec = supervisor_agent.run_pipeline(event_id=event.id, db=db)
        assert rec is not None
        assert rec.id is not None
        assert rec.disruption_event_id == event.id
        assert rec.status == "pending_review"
        assert "allocations" in rec.action_json
        assert len(rec.score_breakdown_json) > 0
        assert len(rec.explanation_text) > 10

        # Verify audit log trail
        logs = db.query(AuditLog).filter(AuditLog.event_id == event.id).all()
        actors = [l.actor for l in logs]
        assert "SUPERVISOR_AGENT" in actors
        assert len(logs) >= 3  # Monitoring, Sourcing, and Final Recommendation steps logged
    finally:
        db.close()
