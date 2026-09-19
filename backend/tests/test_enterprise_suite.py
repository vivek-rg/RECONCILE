"""Comprehensive Enterprise Test Suite for RECONCILE Transformation.

Validates:
1. State-Machine Workflow Engine (transitions, invalid transition rejection, history, domain event outbox)
2. Procurement Decision Ledger (immutable record, explainability timeline, trade-off matrix)
3. Policy-as-Code Engine v1.4 (deterministic rules, thresholds, simulation)
4. Multi-Tier Procurement Risk Graph (graph traversal, disruption blast radius, financial impact)
5. Digital Twin Multi-Scenario Simulator (3-phase: CURRENT_STATE -> SCENARIO -> OPTIMIZED_STATE)
6. 4-Way Financial Reconciliation Engine (quote -> PO -> shipment -> invoice variance analysis)
7. Master Data Quality Engine (stale prices, invalid capacities, inventory runout)
8. Security & Multi-Tenancy Isolation (buyer/seller tenant boundary & agent action permissions)
"""

import pytest
import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.enterprise import (
    Organization,
    Component,
    SupplierProfile,
    SupplierCatalogItem,
    DecisionLedger,
    FinancialReconciliationRecord,
    ProductionLine,
    CustomerOrder,
    Quotation,
    EnterprisePurchaseOrder as PurchaseOrder,
    Shipment,
)
from app.services.workflow_engine import WorkflowEngine, WorkflowEngineError
from app.services.decision_ledger_service import DecisionLedgerService
from app.services.policy_as_code_engine import PolicyAsCodeEngine
from app.services.risk_graph_engine import RiskGraphEngine
from app.services.digital_twin_simulator import DigitalTwinSimulator
from app.services.financial_reconciliation_service import FinancialReconciliationService
from app.services.data_quality_engine import DataQualityEngine
from app.api.routes_governance import AGENT_GOVERNANCE_REGISTRY


@pytest.fixture(scope="function")
def db():
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


def test_state_machine_workflow_engine(db: Session):
    """Verify workflow state machine enforces transitions and records history."""
    engine = WorkflowEngine(db)

    buyer_org = db.query(Organization).filter(Organization.type == "buyer").first()
    assert buyer_org is not None
    rfq_id = f"RFQ-TEST-{uuid.uuid4().hex[:6]}"

    # 1. Valid RFQ State Transition: DRAFT -> SENT
    res = engine.transition_state(
        entity_type="rfq",
        entity_id=rfq_id,
        target_state="SENT",
        actor_id="usr-buyer-01",
        actor_role="buyer_lead",
        organization_id=buyer_org.id,
        reason="Initial supplier broadcast",
    )
    assert res["status"] == "transitioned"
    assert res["to_state"] == "SENT"

    # 2. Reject Invalid State Transition (e.g. SENT directly to AWARDED skipping RESPONSES_RECEIVED/COMPARISON)
    with pytest.raises(WorkflowEngineError) as exc_info:
        engine.transition_state(
            entity_type="rfq",
            entity_id=rfq_id,
            target_state="AWARDED",
            actor_id="usr-buyer-01",
        )
    assert "Invalid workflow transition" in str(exc_info.value)

    # 3. Valid Next Transition: SENT -> RESPONSES_RECEIVED
    res2 = engine.transition_state(
        entity_type="rfq",
        entity_id=rfq_id,
        target_state="RESPONSES_RECEIVED",
        actor_id="system",
    )
    assert res2["to_state"] == "RESPONSES_RECEIVED"

    # 4. Verify chronological transition history
    history = engine.get_transition_history(entity_type="rfq", entity_id=rfq_id)
    assert len(history) >= 2
    assert history[0]["to_state"].upper() == "SENT"
    assert history[1]["to_state"].upper() == "RESPONSES_RECEIVED"


def test_procurement_decision_ledger(db: Session):
    """Verify Decision Ledger records decisions and generates explainability timelines."""
    service = DecisionLedgerService(db)
    buyer_org = db.query(Organization).filter(Organization.type == "buyer").first()
    assert buyer_org is not None

    record = service.record_decision(
        organization_id=buyer_org.id,
        entity_type="sourcing_award",
        entity_id="COMP-RAM-TEST",
        trigger="RFQ Broadcast Evaluation",
        input_dataset_references={"quotations": ["Q1", "Q2"]},
        data_timestamps={"evaluation_time": datetime.now(timezone.utc).isoformat()},
        candidate_suppliers=[
            {"id": "supp-a", "name": "Supplier Alpha", "price": 450.0, "score": 0.95},
            {"id": "supp-b", "name": "Supplier Beta", "price": 490.0, "score": 0.88},
        ],
        rejected_candidates=[
            {"id": "supp-b", "name": "Supplier Beta", "reason": "Higher unit price and lower OTIF score."},
        ],
        constraints={"max_price": 500.0, "min_score": 0.90},
        policy_version="v1.4",
        policy_result={"status": "PASSED", "rules_checked": 5},
        optimization_model="MCDA TOPSIS + Simplex LP Sourcing Solver",
        optimization_parameters={"risk_penalty_weight": 0.4},
        optimization_output={"allocated_supplier": "Supplier Alpha", "units": 20000},
        recommendation="Award 20,000 units to Supplier Alpha at ₹450/unit.",
        expected_financial_impact=9000000.0,
        expected_operational_impact={"lead_time_days": 7, "service_level": "99%"},
        human_approval_requirement=False,
        approver="Automated Governance Sourcing Engine",
        final_decision="AWARDED",
        execution_result={"status": "PO_DISPATCHED", "po_number": "PO-AUTO-001"},
    )

    assert record["decision_id"].startswith("DEC-")

    # Fetch Decision Detail & Timeline
    detail = service.get_decision(record["decision_id"])
    assert detail is not None
    assert detail["policy_version"] == "v1.4"
    assert detail["final_decision"] == "AWARDED"

    timeline = service.get_decision_timeline(record["decision_id"])
    assert timeline["decision_id"] == record["decision_id"]
    assert len(timeline["timeline_events"]) >= 5

    # Check Trade-off Matrix
    tradeoffs = service.get_trade_off_analysis(record["decision_id"])
    assert "selected_candidate" in tradeoffs
    assert len(tradeoffs["rejected_candidates"]) >= 1


def test_policy_as_code_engine(db: Session):
    """Verify deterministic policy v1.4 evaluation and simulation."""
    engine = PolicyAsCodeEngine(db)

    # 1. High value order exceeding ₹1,000,000 requires executive approval
    context_high_val = {
        "order_value": 1500000.0,
        "supplier_score": 0.92,
        "price_increase_pct": 5.0,
        "supplier_concentration_pct": 25.0,
        "is_new_supplier": False,
    }
    eval_res = engine.evaluate_transaction(context_high_val)
    assert eval_res["is_approved"] is True
    assert eval_res["requires_human_approval"] is True
    assert any(a["type"] == "REQUIRE_EXECUTIVE_APPROVAL" for a in eval_res["triggered_actions"])

    # 2. Supplier score below threshold blocks primary supplier selection
    context_low_score = {
        "order_value": 50000.0,
        "supplier_score": 0.65,
        "price_increase_pct": 0.0,
        "supplier_concentration_pct": 10.0,
        "is_new_supplier": False,
    }
    eval_res_low = engine.evaluate_transaction(context_low_score)
    assert eval_res_low["is_approved"] is False
    assert any(a["type"] == "BLOCK_PRIMARY_SELECTION" for a in eval_res_low["triggered_actions"])

    # 3. Simulate Transaction under Policy v1.4
    sim = engine.simulate_transaction(context=context_high_val, policy_version="v1.4")
    assert sim["simulation_status"] == "REQUIRES_EXECUTIVE_APPROVAL"
    assert sim["policy_version"] == "v1.4"


def test_procurement_risk_graph_engine(db: Session):
    """Verify multi-tier risk graph topology and disruption simulation."""
    engine = RiskGraphEngine(db)
    buyer_org = db.query(Organization).filter(Organization.type == "buyer").first()
    assert buyer_org is not None

    # 1. Build Topology
    topo = engine.build_dependency_graph(buyer_org.id)
    assert "nodes" in topo
    assert "links" in topo
    assert topo["summary"]["total_nodes"] > 0

    # 2. Simulate Disruption on First Supplier
    supp = db.query(SupplierProfile).first()
    if supp:
        disruption = engine.simulate_supplier_disruption(supp.id, buyer_org.id)
        assert disruption["disrupted_supplier_id"] == supp.id
        assert "affected_components" in disruption
        assert "affected_production_lines" in disruption
        assert "financial_exposure" in disruption
        assert "recommended_mitigation" in disruption


def test_digital_twin_multi_scenario_simulator(db: Session):
    """Verify 3-phase digital twin simulation (CURRENT -> SCENARIO -> OPTIMIZED)."""
    simulator = DigitalTwinSimulator(db)

    # 1. Price Shock Simulation (+15%)
    res_price = simulator.run_simulation(scenario_type="price_shock", magnitude_pct=15.0)
    assert res_price["scenario_type"] == "price_shock"
    assert res_price["current_state"]["state_name"] == "CURRENT_STATE"
    assert res_price["scenario_state"]["state_name"] == "SCENARIO"
    assert res_price["optimized_state"]["state_name"] == "OPTIMIZED_STATE"
    assert res_price["scenario_state"]["total_spend"] > res_price["current_state"]["total_spend"]
    assert res_price["optimized_state"]["total_spend"] <= res_price["scenario_state"]["total_spend"]

    # 2. Supplier Failure Simulation
    res_fail = simulator.run_simulation(scenario_type="supplier_failure")
    assert res_fail["scenario_type"] == "supplier_failure"
    assert res_fail["scenario_state"]["service_level_pct"] < res_fail["current_state"]["service_level_pct"]
    assert res_fail["optimized_state"]["service_level_pct"] > res_fail["scenario_state"]["service_level_pct"]


def test_financial_reconciliation_4way_match(db: Session):
    """Verify 4-way commercial match and variance calculation."""
    service = FinancialReconciliationService(db)
    buyer_org = db.query(Organization).filter(Organization.type == "buyer").first()
    assert buyer_org is not None

    # Exact match case
    rec_cleared = service.perform_reconciliation(
        organization_id=buyer_org.id,
        invoice_number="INV-TEST-001",
        actual_invoiced_amount=50000.0,
        actual_quantity_received=1000.0,
        actual_freight_billed=0.0,
        actual_tax_billed=0.0,
    )
    assert rec_cleared["status"] in ["CLEARED", "MINOR_DISCREPANCY"]
    assert "net_landed_variance" in rec_cleared

    # Discrepancy case (overbilled invoice +₹15,000 against PO)
    sample_po = db.query(PurchaseOrder).first()
    po_id = sample_po.id if sample_po else None
    base_po_amt = sample_po.total_amount if sample_po else 50000.0

    rec_variance = service.perform_reconciliation(
        organization_id=buyer_org.id,
        invoice_number="INV-TEST-002",
        purchase_order_id=po_id,
        actual_invoiced_amount=base_po_amt + 15000.0,
        actual_quantity_received=1000.0,
        actual_freight_billed=5000.0,
        actual_tax_billed=2000.0,
    )
    assert rec_variance["status"] in ["MINOR_DISCREPANCY", "MAJOR_VARIANCE"]
    assert rec_variance["net_landed_variance"] != 0.0


def test_data_quality_engine(db: Session):
    """Verify master data auditor identifies data defects and calculates health score."""
    engine = DataQualityEngine(db)
    buyer_org = db.query(Organization).filter(Organization.type == "buyer").first()
    assert buyer_org is not None

    audit = engine.audit_organization_data(organization_id=buyer_org.id, persist_issues=False)
    assert "overall_score" in audit
    assert "status" in audit
    assert audit["status"] in ["HEALTHY", "WARNINGS", "CRITICAL"]
    assert isinstance(audit["issues"], list)


def test_agent_boundaries_and_multi_tenancy():
    """Verify agent boundaries: Buyer Agent cannot access private seller costs/margins; Seller Agent cannot view competitors."""
    buyer_agent = next((a for a in AGENT_GOVERNANCE_REGISTRY if a["agent_id"] == "buyer_sourcing_agent"), None)
    seller_agent = next((a for a in AGENT_GOVERNANCE_REGISTRY if a["agent_id"] == "seller_sales_agent"), None)

    assert buyer_agent is not None
    assert seller_agent is not None

    # Verify Buyer Agent blocked actions
    assert "access_seller_private_costs" in buyer_agent["blocked_operations"]
    assert "access_seller_margin_floors" in buyer_agent["blocked_operations"]
    assert buyer_agent["action_matrix"]["view_competitor_bids"] == "BLOCKED"
    assert buyer_agent["action_matrix"]["modify_seller_margins"] == "BLOCKED"

    # Verify Seller Agent blocked actions
    assert "access_competitor_catalogs" in seller_agent["blocked_operations"]
    assert "access_buyer_private_budgets" in seller_agent["blocked_operations"]
    assert seller_agent["action_matrix"]["discount_below_margin_floor"] == "BLOCKED"
    assert seller_agent["action_matrix"]["reveal_internal_bom_cost"] == "BLOCKED"
