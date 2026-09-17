"""Unit tests for Ingestion, Cleansing, and Normalization Service"""
import pytest
import uuid
from app.services.ingestion import IngestionService


def test_clean_text():
    assert IngestionService.clean_text("  Apex   Semiconductor  \n\t") == "Apex Semiconductor"
    assert IngestionService.clean_text(None, default="Fallback") == "Fallback"


def test_clamp_value():
    assert IngestionService.clamp_value(145.0, 0.0, 100.0) == 100.0
    assert IngestionService.clamp_value(-15.0, 0.0, 100.0) == 0.0
    assert IngestionService.clamp_value(45.5, 0.0, 100.0) == 45.5


def test_currency_normalization():
    # EUR conversion at 1.08
    amount_usd, curr = IngestionService.normalize_currency(100.0, "EUR")
    assert curr == "USD"
    assert amount_usd == 108.0

    # JPY conversion at 0.0064
    amount_usd, curr = IngestionService.normalize_currency(10000.0, "JPY")
    assert curr == "USD"
    assert amount_usd == 64.0

    # USD unchanged
    amount_usd, curr = IngestionService.normalize_currency(50.0, "USD")
    assert curr == "USD"
    assert amount_usd == 50.0


@pytest.mark.asyncio
async def test_csv_ingestion_with_cleansing():
    from app.core.database import AsyncSessionLocal

    random_suffix = str(uuid.uuid4())[:8].upper()
    csv_data = f"""code,name,country,region,risk_score,average_lead_time_days,max_monthly_capacity_units
SUP-CSV-A-{random_suffix},  New Dynamic Supplier GmbH  ,Germany,EMEA,15.5,10,30000
SUP-CSV-B-{random_suffix},Corrupt Record Corp,,Global,180.0,4,5000
"""
    async with AsyncSessionLocal() as session:
        response = await IngestionService().ingest_csv_suppliers(session, csv_data)
        assert response.status in ["SUCCESS", "PARTIAL_SUCCESS"]
        assert response.records_received == 2
        assert response.records_valid + response.records_cleansed == 2
