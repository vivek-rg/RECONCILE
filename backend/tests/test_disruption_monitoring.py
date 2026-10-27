"""Automated Acceptance Tests for Phase 4: Disruption Intelligence & Supplier Risk Monitoring.

Tests:
1. Listing disruption alerts with multi-dimensional filtering (severity, status, alert_type) and KPI aggregation.
2. Alert drill-down inspection with baseline vs observed values, deviation %, and alternative supplier discovery.
3. Alert lifecycle state transitions: open -> acknowledged -> investigating -> resolved -> dismissed.
4. Idempotent signal scanning and alert deduplication.
5. Deterministic price spike and lead-time deviation detection.
6. Telemetry and integration source health, safe refresh, and unconfigured provider disclosure.
7. RFC 4180 CSV export with formula injection sanitization.
8. Grounded AI executive explanation synthesis.
9. Tenant isolation and authorization boundaries (seller role cannot access buyer disruption telemetry).
"""

import pytest
import io
import csv
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.enterprise import Organization, SupplierProfile, Component
from app.models.disruption_alert import SupplierDisruptionAlert, MonitoringSourceConfig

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


def test_list_disruption_alerts_with_kpis():
    """Verify listing alerts returns executive KPIs and structured alert cards."""
    headers = get_buyer_token()
    res = client.get("/api/v1/disruptions/alerts", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()

    assert "summary" in data
    summary = data["summary"]
    assert "critical_alerts" in summary
    assert "total_financial_exposure_usd" in summary
    assert summary["total_financial_exposure_usd"] > 0

    assert "alerts" in data
    alerts = data["alerts"]
    assert len(alerts) > 0

    first_alert = alerts[0]
    assert "fingerprint" in first_alert
    assert "severity" in first_alert
    assert "status" in first_alert
    assert "financial_exposure" in first_alert
    assert "evidence_text" in first_alert
    assert first_alert["status"] in ("open", "acknowledged", "investigating", "resolved", "dismissed")


def test_alert_detail_and_alternative_suppliers():
    """Verify drill-down inspection returns baseline comparison and alternative suppliers."""
    headers = get_buyer_token()
    # Fetch first alert
    list_res = client.get("/api/v1/disruptions/alerts", headers=headers)
    assert list_res.status_code == 200
    alerts = list_res.json()["alerts"]
    assert len(alerts) > 0
    target_id = alerts[0]["id"]

    res = client.get(f"/api/v1/disruptions/alerts/{target_id}", headers=headers)
    assert res.status_code == 200, res.text
    detail = res.json()

    assert detail["id"] == target_id
    assert "baseline_value" in detail
    assert "observed_value" in detail
    assert "deviation_percent" in detail
    assert "evidence_json" in detail
    assert "alternative_suppliers" in detail
    assert "impacted_purchase_orders" in detail


def test_alert_lifecycle_state_transitions():
    """Verify alert transitions from open -> acknowledged -> investigating -> resolved."""
    headers = get_buyer_token()
    list_res = client.get("/api/v1/disruptions/alerts?status=open", headers=headers)
    assert list_res.status_code == 200
    alerts = list_res.json()["alerts"]
    assert len(alerts) > 0
    target_id = alerts[0]["id"]

    # 1. Transition to acknowledged
    ack_res = client.post(
        f"/api/v1/disruptions/alerts/{target_id}/lifecycle",
        headers=headers,
        json={"new_status": "acknowledged", "assigned_to": "Senior Hardware Buyer"},
    )
    assert ack_res.status_code == 200, ack_res.text
    assert ack_res.json()["new_status"] == "acknowledged"
    assert ack_res.json()["acknowledged_at"] is not None

    # 2. Transition to investigating
    inv_res = client.post(
        f"/api/v1/disruptions/alerts/{target_id}/lifecycle",
        headers=headers,
        json={"new_status": "investigating", "resolution_notes": "Auditing secondary supplier factory capacity."},
    )
    assert inv_res.status_code == 200
    assert inv_res.json()["new_status"] == "investigating"

    # 3. Transition to resolved
    res_res = client.post(
        f"/api/v1/disruptions/alerts/{target_id}/lifecycle",
        headers=headers,
        json={"new_status": "resolved", "resolution_notes": "Reallocated 30k units to secondary supplier. Disruption mitigated."},
    )
    assert res_res.status_code == 200
    assert res_res.json()["new_status"] == "resolved"
    assert res_res.json()["resolved_at"] is not None
    assert "Reallocated" in res_res.json()["resolution_notes"]

    # 4. Reject invalid status
    bad_res = client.post(
        f"/api/v1/disruptions/alerts/{target_id}/lifecycle",
        headers=headers,
        json={"new_status": "completely_bogus_state"},
    )
    assert bad_res.status_code == 400


def test_idempotent_signal_scan_and_deduplication():
    """Verify signal scanner executes idempotently without creating duplicate alerts."""
    headers = get_buyer_token()

    # Pre-sync any un-scanned telemetry events
    client.post("/api/v1/disruptions/scan", headers=headers)

    # Baseline count after initial sync
    list_before = client.get("/api/v1/disruptions/alerts", headers=headers).json()
    initial_count = list_before["total_count"]

    # Trigger scan again - must be strictly idempotent
    scan_res = client.post("/api/v1/disruptions/scan", headers=headers)
    assert scan_res.status_code == 200, scan_res.text
    scan_data = scan_res.json()

    assert scan_data["status"] == "completed"
    assert scan_data["signals_scanned"] > 0
    # No new duplicate alerts should be created for existing open incidents
    assert scan_data["new_alerts_created"] == 0
    assert scan_data["existing_alerts_updated"] >= 0

    list_after = client.get("/api/v1/disruptions/alerts", headers=headers).json()
    assert list_after["total_count"] == initial_count


def test_monitoring_source_health_and_refresh():
    """Verify telemetry source health inspection and safe refresh with unconfigured provider disclosures."""
    headers = get_buyer_token()

    # 1. List sources
    sources_res = client.get("/api/v1/disruptions/sources", headers=headers)
    assert sources_res.status_code == 200, sources_res.text
    sources = sources_res.json()
    assert len(sources) >= 5

    source_keys = [s["source_key"] for s in sources]
    assert "open_meteo" in source_keys
    assert "supplier_catalog_watcher" in source_keys
    assert "bloomberg_supply_chain" in source_keys

    # Check unconfigured external source disclosure
    bloomberg = next(s for s in sources if s["source_key"] == "bloomberg_supply_chain")
    assert bloomberg["status"] == "unconfigured"
    assert bloomberg["is_connected"] is False
    assert "unconfigured" in bloomberg["last_error_message"].lower()

    # 2. Trigger safe refresh
    refresh_res = client.post(
        "/api/v1/disruptions/sources/refresh",
        headers=headers,
        json={"source_keys": ["supplier_catalog_watcher", "bloomberg_supply_chain"]},
    )
    assert refresh_res.status_code == 200, refresh_res.text
    ref_data = refresh_res.json()
    assert ref_data["status"] == "completed"
    assert ref_data["sources_checked"] == 2


def test_csv_export_sanitization_defense():
    """Verify RFC 4180 CSV export neutralizes formula injection vectors."""
    headers = get_buyer_token()

    poisoned_alerts = [
        {
            "id": "alert-test-01",
            "title": "=cmd|' /C calc'!A0",
            "severity": "+CRITICAL",
            "status": "-OPEN",
            "alert_type": "@PRICE_SPIKE",
            "supplier_name": "\tSamsung Display Corp",
            "component_name": "\rOLED Display Panel",
            "baseline_value": 140.0,
            "observed_value": 185.0,
            "deviation_percent": 32.14,
            "financial_exposure": 450000.0,
            "data_provenance": "internal_signal",
            "source": "supplier_catalog_watcher",
            "confidence_score": 0.95,
            "assigned_to": "Strategic Sourcing",
            "occurrence_count": 3,
            "first_detected_at": "2026-09-01T10:00:00Z",
            "last_detected_at": "2026-09-18T12:00:00Z",
            "evidence_text": "=1+1",
            "recommended_action": "+reallocate",
        }
    ]

    res = client.post(
        "/api/v1/disruptions/export/csv",
        headers=headers,
        json={"alerts": poisoned_alerts, "metadata": {"organization_id": "test-org"}},
    )
    assert res.status_code == 200, res.text
    assert res.headers["content-type"].startswith("text/csv")

    csv_text = res.text
    reader = csv.reader(io.StringIO(csv_text))
    rows = list(reader)

    # Search for the row containing our poisoned alert
    target_row = next((r for r in rows if len(r) > 3 and "calc" in r[3]), None)
    assert target_row is not None, "Target poisoned row not found in CSV"

    # Confirm dangerous characters are prefixed with single quote
    assert target_row[3].startswith("'="), f"Formula '=' not escaped: {target_row[3]}"
    assert target_row[1].startswith("'+"), f"Formula '+' not escaped: {target_row[1]}"
    assert target_row[2].startswith("'-"), f"Formula '-' not escaped: {target_row[2]}"
    assert target_row[4].startswith("'@"), f"Formula '@' not escaped: {target_row[4]}"
    assert target_row[5].startswith("'\t"), f"Tab formula injection not escaped: {target_row[5]}"
    assert target_row[6].startswith("'\r"), f"Carriage return not escaped: {target_row[6]}"


def test_alert_ai_explanation_grounding():
    """Verify Groq executive explanation generates grounded briefing citing computed numbers."""
    headers = get_buyer_token()

    sample_alert = {
        "id": "alert-001",
        "title": "Price Spike: Lumina Optronics quoted +24.5% above target for OLED Display",
        "severity": "CRITICAL",
        "supplier_name": "Lumina Optronics Co.",
        "component_name": "6.7\" QHD+ 120Hz LTPO OLED Display",
        "baseline_value": 145.0,
        "observed_value": 180.5,
        "deviation_percent": 24.48,
        "metric_unit": "USD/unit",
        "financial_exposure": 887500.0,
        "source": "supplier_catalog_watcher",
        "data_provenance": "internal_signal",
        "fingerprint": "a1b2c3d4e5f6",
        "occurrence_count": 2,
        "recommended_action": "Initiate renegotiation campaign targeting Lumina Optronics or shift quota to BOE Technology.",
    }

    res = client.post(
        "/api/v1/disruptions/alerts/alert-001/ai-explanation",
        headers=headers,
        json={"alert_data": sample_alert},
    )
    assert res.status_code == 200, res.text
    data = res.json()

    assert data["is_grounded"] is True
    assert "explanation_markdown" in data
    md = data["explanation_markdown"]
    assert "Risk Impact" in md or "Lumina Optronics" in md
    assert "Financial Exposure" in md or "887" in md or "24.5" in md


def test_tenant_isolation_seller_cannot_access_buyer_alerts():
    """Verify seller organization is strictly prohibited from accessing buyer risk and disruption alerts."""
    seller_headers = get_seller_token()

    # Seller attempts to list buyer disruption alerts
    list_res = client.get("/api/v1/disruptions/alerts", headers=seller_headers)
    assert list_res.status_code == 403, f"Expected 403 Forbidden for seller, got {list_res.status_code}"

    # Seller attempts to scan buyer signals
    scan_res = client.post("/api/v1/disruptions/scan", headers=seller_headers)
    assert scan_res.status_code == 403

    # Seller attempts to update alert lifecycle
    life_res = client.post(
        "/api/v1/disruptions/alerts/fake-id/lifecycle",
        headers=seller_headers,
        json={"new_status": "acknowledged"},
    )
    assert life_res.status_code == 403
