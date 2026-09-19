"""Automated test suite for Phase 2: Data Ingestion & Signal Sources."""

import pytest
import io
import uuid
from app.db.session import SessionLocal
from app.models.supplier import Supplier, SupplierProduct
from app.models.disruption_event import DisruptionEvent
from app.integration.weather_client import evaluate_weather_severity, poll_weather_signals
from app.integration.disruption_feed import load_sample_curated_feed, ingest_disruption_feed_item
from app.integration.webhook_listener import process_webhook_event
from app.integration.csv_ingest import ingest_suppliers_csv
from app.integration.erp_connector_stub import erp_stub


def test_weather_severity_evaluation():
    """Verify deterministic weather severity logic against thresholds."""
    # Critical condition
    crit = evaluate_weather_severity({
        "wind_speed_10m": [25.0, 45.0, 88.0, 30.0],
        "precipitation": [5.0, 10.0, 120.0]
    })
    assert crit["is_severe"] is True
    assert crit["severity"] == "critical"
    assert crit["max_wind_kmh"] == 88.0

    # Normal condition
    norm = evaluate_weather_severity({
        "wind_speed_10m": [15.0, 20.0, 25.0],
        "precipitation": [0.0, 1.0, 2.0]
    })
    assert norm["is_severe"] is False
    assert norm["severity"] == "low"


def test_disruption_feed_ingest():
    """Verify curated disruption feed loader creates correctly tagged disruption_events."""
    db = SessionLocal()
    try:
        events = load_sample_curated_feed(db=db)
        assert len(events) >= 2
        for ev in events:
            assert ev.type == "disruption"
            assert ev.data_provenance == "real"
            assert ev.source == "curated_logistics_feed"
            assert ev.raw_payload_json is not None
            assert "title" in ev.raw_payload_json
    finally:
        db.close()


def test_webhook_price_update_and_event():
    """Verify webhook processing updates supplier_products and creates price_shock event."""
    db = SessionLocal()
    try:
        sp = db.query(SupplierProduct).first()
        assert sp is not None
        supplier = db.query(Supplier).filter(Supplier.id == sp.supplier_id).first()
        assert supplier is not None

        # Fetch original price
        orig_price = sp.price

        payload = {
            "event_type": "price_shock",
            "supplier_id": supplier.id,
            "product_id": sp.product_id,
            "price_change_pct": 25.0,
            "severity": "high",
            "source": "supplier_test_portal"
        }

        event = process_webhook_event(payload, db=db)
        assert event.type == "price_shock"
        assert event.severity == "high"

        # Verify updated price in supplier_products
        db.refresh(sp)
        expected_price = round(orig_price * 1.25, 2)
        assert abs(sp.price - expected_price) < 0.05
    finally:
        db.close()


def test_csv_ingest_normalization():
    """Verify CSV ingestion normalizes data and assigns data_provenance."""
    db = SessionLocal()
    try:
        unique_suffix = uuid.uuid4().hex[:6]
        supp_name_1 = f"CSV Onboarded Supplier Alpha {unique_suffix}"
        supp_name_2 = f"CSV Onboarded Supplier Beta {unique_suffix}"

        csv_content = f"""name,category,location,lat,lng,capacity,reliability_score,product_name,price,lead_time_days,uom
{supp_name_1},Packaging Materials,Austin TX,30.2672,-97.7431,90000,0.97,Custom Heavy Boxes,22.50,6,boxes
{supp_name_2},Packaging Materials,San Antonio TX,29.4241,-98.4936,85000,0.95,Industrial Stretch Film,31.00,5,rolls
"""
        res = ingest_suppliers_csv(
            file_bytes=csv_content.encode("utf-8"),
            filename=f"test_suppliers_{unique_suffix}.csv",
            default_provenance="real_directory",
            db=db
        )
        assert res["status"] == "success"
        assert res["suppliers_created"] == 2

        supp_alpha = db.query(Supplier).filter(Supplier.name == supp_name_1).first()
        assert supp_alpha is not None
        assert supp_alpha.data_provenance == "real_directory"
        assert supp_alpha.location == "Austin TX"
    finally:
        db.close()


def test_erp_connector_stub():
    """Verify ERP connector stub interface returns mock PO sync and push confirmation."""
    assert erp_stub.connect("https://sap.example.com", "dummy_token") is True
    orders = erp_stub.fetch_open_purchase_orders()
    assert len(orders) >= 1
    assert orders[0]["status"] == "APPROVED_OPEN"

    push_res = erp_stub.push_purchase_order_draft({"po_id": "PO-1234", "total": 50000.0})
    assert push_res["status"] == "STUB_SUCCESS"
    assert "external_reference_id" in push_res
