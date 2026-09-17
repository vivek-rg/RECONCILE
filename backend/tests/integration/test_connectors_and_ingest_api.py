"""Integration tests for Connectors & Ingestion REST APIs"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_connector_statuses(async_client: AsyncClient):
    response = await async_client.get("/api/v1/connectors/status")
    assert response.status_code == 200
    connectors = response.json()
    assert len(connectors) >= 4
    names = [c["type"] for c in connectors]
    assert "ERP" in names
    assert "WMS" in names
    assert "TMS" in names
    assert "EXTERNAL_SIGNALS" in names


@pytest.mark.asyncio
async def test_sync_erp_connector(async_client: AsyncClient):
    response = await async_client.post("/api/v1/connectors/sync/erp")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "synced_records" in data


@pytest.mark.asyncio
async def test_sync_wms_connector(async_client: AsyncClient):
    response = await async_client.post("/api/v1/connectors/sync/wms")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "updated_inventory_records" in data


@pytest.mark.asyncio
async def test_sync_tms_connector(async_client: AsyncClient):
    response = await async_client.post("/api/v1/connectors/sync/tms")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "synced_shipments" in data


@pytest.mark.asyncio
async def test_sync_signals_connector(async_client: AsyncClient):
    response = await async_client.post("/api/v1/connectors/sync/signals")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"


@pytest.mark.asyncio
async def test_ingest_price_json_with_foreign_currency(async_client: AsyncClient):
    payload = [
        {
            "supplier_code": "SUP-001",
            "product_sku": "MCU-32X-PRO",
            "unit_price": 10.0,
            "currency": "EUR",  # 10 EUR -> ~10.80 USD
            "lead_time_days": 12,
            "min_quantity": 500,
        }
    ]
    response = await async_client.post("/api/v1/ingest/json/prices", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["records_received"] == 1
    assert data["records_cleansed"] + data["records_valid"] == 1


@pytest.mark.asyncio
async def test_ingest_webhook_event(async_client: AsyncClient):
    event_payload = {
        "source": "Weather API",
        "signal_type": "TYPHOON_ALERT",
        "headline": "Severe Storm Disrupting Port Operations at Keelung",
        "payload": {"wind_speed": 110, "port": "Keelung"},
        "confidence": 0.95,
        "country": "Taiwan",
    }
    response = await async_client.post("/api/v1/ingest/webhook", json=event_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "INGESTED"
    assert data["headline"] == "Severe Storm Disrupting Port Operations at Keelung"
    assert "signal_id" in data
