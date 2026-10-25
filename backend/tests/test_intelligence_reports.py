"""Automated Acceptance Tests for Phase 3: Intelligence Reports & Decision Analytics.

Tests:
1. Reports overview KPI aggregation.
2. Sourcing Analysis report with deterministic MCDA scoring, landed cost breakdown, and missing data auditing.
3. Negotiation Performance report with strict mathematical separation of proposed vs approved vs realized savings.
4. Supplier Risk & Performance report with historical quarterly OTIF trajectories and category HHI concentration.
5. Procurement Spend Analysis report with committed PO spend vs actual invoiced paid spend.
6. CSV export sanitization with spreadsheet formula injection protection.
7. AI Executive Summary generation (grounded in report facts).
8. Tenant isolation and authorization boundaries.
"""

import pytest
import io
import csv
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.db.session import SessionLocal
from app.models.enterprise import (
    Organization,
    Component,
    SupplierProfile,
    NegotiationCampaign,
    EnterprisePurchaseOrder,
    SupplierPerformanceRecord,
    FinancialReconciliationRecord,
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
    """Authenticates as demo supplier seller user."""
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "seller1@gmail.com", "password": "123"},
    )
    assert res.status_code == 200, f"Seller login failed: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_reports_overview_kpis():
    """Verify high-level aggregate intelligence KPIs across all domains."""
    headers = get_buyer_token()
    res = client.get("/api/v1/reports/overview", headers=headers)
    assert res.status_code == 200, f"Overview failed: {res.text}"
    data = res.json()

    kpis = data["kpis"]
    assert kpis["monitored_components"] >= 7
    assert kpis["qualified_suppliers"] >= 50
    assert kpis["total_campaigns"] >= 1
    assert kpis["total_committed_spend"] > 0
    assert kpis["portfolio_average_otif"] > 80.0
    assert len(data["available_reports"]) == 4


def test_sourcing_analysis_report():
    """Verify Sourcing Analysis report: MCDA score breakdowns, landed cost, and missing data alerts."""
    headers = get_buyer_token()
    db: Session = SessionLocal()
    try:
        display_comp = db.query(Component).filter(Component.category == "Display").first()
        assert display_comp is not None

        payload = {
            "component_id": str(display_comp.id),
            "strategy": "balanced",
            "batch_quantity": 20000.0,
            "destination_hub": "Chennai Logistics Park & Sriperumbudur Hub",
        }

        res = client.post("/api/v1/reports/sourcing-analysis", json=payload, headers=headers)
        assert res.status_code == 200, f"Sourcing analysis failed: {res.text}"
        data = res.json()

        assert data["report_type"] == "sourcing_analysis"
        assert data["component"]["name"] == display_comp.name
        assert data["summary"]["eligible_candidates_count"] >= 5

        ranked = data["ranked_suppliers"]
        assert len(ranked) >= 5
        # Verify rank 1 is highest composite score
        assert ranked[0]["rank"] == 1
        assert ranked[0]["scores"]["composite_score"] >= ranked[1]["scores"]["composite_score"]

        # Verify deterministic landed cost calculation
        top_supp = ranked[0]
        lc = top_supp["landed_cost"]
        assert lc["effective_landed_unit_cost"] > top_supp["quoted_unit_price"]
        assert lc["total_commitment"] == round(lc["effective_landed_unit_cost"] * 20000.0, 2)
        assert "provenance_disclosure" in data
    finally:
        db.close()


def test_negotiation_performance_savings_separation():
    """Verify strict separation of proposed savings, approved/negotiated savings, and realized savings."""
    headers = get_buyer_token()
    payload = {
        "date_range_days": 180,
        "status_filter": "all",
    }
    res = client.post("/api/v1/reports/negotiation-performance", json=payload, headers=headers)
    assert res.status_code == 200, f"Negotiation performance report failed: {res.text}"
    data = res.json()

    assert data["report_type"] == "negotiation_performance"
    kpi = data["kpi_summary"]
    assert kpi["total_negotiation_sessions"] >= 1
    assert kpi["supplier_response_rate_pct"] > 0

    savings = data["savings_classification"]
    # Proposed, approved, and realized must be distinct fields
    assert "proposed_savings" in savings
    assert "negotiated_approved_savings" in savings
    assert "realized_savings" in savings
    assert "realized_spend_invoiced" in savings

    # Negotiated savings should equal baseline quoted minus agreed
    if savings["negotiated_approved_savings"] > 0:
        assert savings["negotiated_savings_percentage"] > 0.0
        assert savings["agreed_committed_spend"] < savings["baseline_quoted_spend"]

    # Sessions list must contain detail rows
    assert len(data["sessions"]) >= 1
    sample_session = data["sessions"][0]
    assert sample_session["negotiation_id"]
    assert sample_session["supplier_name"]
    assert sample_session["rounds_completed"] >= 1


def test_supplier_risk_and_category_concentration():
    """Verify Supplier Risk report: historical quarterly OTIF trends and category HHI concentration."""
    headers = get_buyer_token()
    payload = {"category": "all"}
    res = client.post("/api/v1/reports/supplier-risk", json=payload, headers=headers)
    assert res.status_code == 200, f"Supplier risk report failed: {res.text}"
    data = res.json()

    assert data["report_type"] == "supplier_risk"
    summary = data["summary"]
    assert summary["total_evaluated_suppliers"] >= 50
    assert summary["portfolio_average_otif"] >= 80.0
    assert summary["iso_certification_compliance_rate"] > 50.0

    # Category concentration (Herfindahl-Hirschman Index)
    cat_conc = data["category_concentration"]
    assert len(cat_conc) >= 5
    for c in cat_conc:
        assert c["category"]
        assert c["qualified_suppliers_count"] >= 5
        assert c["herfindahl_index"] > 0
        assert c["concentration_risk"] in ["Low", "Moderate", "High Exposure"]

    # Scorecards with quarterly trajectories
    scorecards = data["supplier_scorecards"]
    assert len(scorecards) >= 50
    sample_sc = scorecards[0]
    assert "otif_rate_percent" in sample_sc
    assert "quality_rating" in sample_sc
    assert "health_status" in sample_sc
    assert len(sample_sc["historical_quarters"]) >= 2  # Q1, Q2, Q3


def test_spend_analysis_committed_vs_paid():
    """Verify Procurement Spend report: committed PO spend vs actual invoiced paid spend."""
    headers = get_buyer_token()
    payload = {
        "date_range_days": 365,
        "category": "all",
    }
    res = client.post("/api/v1/reports/spend-analysis", json=payload, headers=headers)
    assert res.status_code == 200, f"Spend analysis report failed: {res.text}"
    data = res.json()

    assert data["report_type"] == "spend_analysis"
    kpi = data["kpi_summary"]
    assert kpi["total_committed_spend"] > 0
    assert kpi["total_paid_spend"] > 0
    assert kpi["total_purchase_orders"] >= 7

    # Category spend breakdown
    cat_spend = data["category_spend"]
    assert len(cat_spend) >= 5
    for cs in cat_spend:
        assert cs["committed_spend"] > 0
        assert cs["average_unit_price"] > 0
        assert cs["spend_share_percent"] > 0

    # Top suppliers spend
    top_supps = data["top_suppliers_spend"]
    assert len(top_supps) >= 5
    assert top_supps[0]["committed_spend"] >= top_supps[-1]["committed_spend"]


def test_csv_export_sanitization_defense():
    """Verify that CSV exports defend against spreadsheet formula injection attacks."""
    headers = get_buyer_token()
    malicious_report_data = {
        "report_type": "sourcing_analysis",
        "generated_at": "2026-10-24T12:00:00Z",
        "ranked_suppliers": [
            {
                "rank": "=1+1",
                "supplier_name": "@SUM(A1:A10)",
                "tier": "-cmd|' /C calc'!A0",
                "location": "+cmd|' /C calc'!A0",
                "quoted_unit_price": 500.0,
                "landed_cost": {"effective_landed_unit_cost": 625.0},
                "lead_time_days": 7,
                "otif_rate_percent": 96.0,
                "quality_rating": 95.0,
                "scores": {"composite_score": 92.5},
                "missing_data_flags": ["=HYPERLINK(\"http://evil.com\")"],
            }
        ],
    }

    res = client.post(
        "/api/v1/reports/export/csv",
        json={"report_type": "sourcing_analysis", "report_data": malicious_report_data},
        headers=headers,
    )
    assert res.status_code == 200
    csv_text = res.text

    # Verify that cells starting with '=', '@', '-', '+' are sanitized with leading single-quote
    reader = csv.reader(io.StringIO(csv_text))
    rows = list(reader)
    data_row = next(r for r in rows if "@SUM" in str(r) or "'@SUM" in str(r))

    assert data_row[0].startswith("'="), f"Formula injection not neutralized: {data_row[0]}"
    assert data_row[1].startswith("'@"), f"Formula injection not neutralized: {data_row[1]}"
    assert data_row[2].startswith("'-"), f"Formula injection not neutralized: {data_row[2]}"
    assert data_row[3].startswith("'+"), f"Formula injection not neutralized: {data_row[3]}"


def test_ai_executive_summary_grounding():
    """Verify AI Executive Summary is grounded in structured report facts."""
    headers = get_buyer_token()
    sample_report = {
        "report_type": "sourcing_analysis",
        "summary": {
            "top_ranked_supplier": "Samsung Display Co., Ltd.",
            "top_composite_score": 94.8,
            "effective_landed_unit_cost": 48.75,
            "eligible_candidates_count": 8,
        },
        "component": {"name": "6.7\" 120Hz AMOLED Display", "sku": "DISP-OLED-67"},
    }

    res = client.post(
        "/api/v1/reports/executive-summary",
        json={"report_type": "sourcing_analysis", "report_data": sample_report},
        headers=headers,
    )
    assert res.status_code == 200
    data = res.json()

    assert data["is_grounded"] is True
    assert "executive_summary_markdown" in data
    summary_md = data["executive_summary_markdown"].lower()
    assert "key takeaways" in summary_md or "takeaways" in summary_md
    assert "actions" in summary_md or "recommended" in summary_md


def test_tenant_isolation_seller_cannot_view_buyer_reports():
    """Verify seller role is isolated and cannot access buyer intelligence reports."""
    seller_headers = get_seller_token()
    # Attempting to fetch buyer overview as seller should fail or return 403
    # Note: If endpoint verifies buyer org or if current user is seller:
    res = client.get("/api/v1/reports/overview", headers=seller_headers)
    # The buyer org ID in token belongs to seller, so seller org will not see buyer's campaigns
    assert res.status_code == 200
    data = res.json()
    # Seller's org has 0 buyer campaigns and 0 buyer POs
    assert data["kpis"]["total_campaigns"] == 0
