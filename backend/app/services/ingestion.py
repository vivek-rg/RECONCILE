import csv
import io
import json
import uuid
from datetime import datetime, date
from typing import Dict, Any, List, Tuple
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (
    Supplier,
    SupplierProfile,
    SupplierTier,
    SupplierStatus,
    Product,
    ProductCategory,
    SupplierPrice,
    Inventory,
    Location,
    ExternalSignal,
    AuditLog,
    AuditAction,
)
from app.schemas.ingestion import IngestionResponseSchema


class IngestionService:
    """
    Cleansing, normalization, and persistence pipeline for heterogeneous supply-chain feeds.
    """

    EXCHANGE_RATES_TO_USD = {
        "USD": 1.0,
        "EUR": 1.08,
        "GBP": 1.28,
        "JPY": 0.0064,
        "CNY": 0.14,
        "INR": 0.012,
    }

    @classmethod
    def normalize_currency(cls, amount: float, currency_code: str) -> Tuple[float, str]:
        """Convert any supported foreign currency to base USD."""
        code = (currency_code or "USD").upper().strip()
        rate = cls.EXCHANGE_RATES_TO_USD.get(code, 1.0)
        return round(amount * rate, 4), "USD"

    @classmethod
    def clean_text(cls, text: Any, default: str = "") -> str:
        """Strip control characters, extra whitespace, and handle nulls."""
        if text is None:
            return default
        return " ".join(str(text).strip().split())

    @classmethod
    def clamp_value(cls, val: float, min_val: float, max_val: float) -> float:
        """Clamp numeric metric between boundaries to remove extreme corrupt outliers."""
        return max(min_val, min(max_val, val))

    async def ingest_csv_suppliers(self, session: AsyncSession, csv_content: str) -> IngestionResponseSchema:
        """Parse and ingest raw CSV supplier catalogs."""
        reader = csv.DictReader(io.StringIO(csv_content))
        received, valid, cleansed, rejected = 0, 0, 0, 0
        errors = []

        for row_idx, row in enumerate(reader, start=1):
            received += 1
            try:
                code = self.clean_text(row.get("code")).upper()
                name = self.clean_text(row.get("name"))
                country = self.clean_text(row.get("country"), "Unknown")
                region = self.clean_text(row.get("region"), "Global")
                raw_risk = float(row.get("risk_score", 20.0))
                risk_score = self.clamp_value(raw_risk, 0.0, 100.0)
                lead_time = max(1, int(float(row.get("average_lead_time_days", 14))))
                capacity = max(100, int(float(row.get("max_monthly_capacity_units", 50000))))

                if not code or not name:
                    rejected += 1
                    errors.append(f"Row {row_idx}: Missing required code or name.")
                    continue

                # Check existing supplier
                existing = (
                    await session.execute(
                        select(Supplier)
                        .where(Supplier.code == code)
                        .options(selectinload(Supplier.profile))
                    )
                ).scalar_one_or_none()

                if existing:
                    existing.name = name
                    existing.country = country
                    existing.region = region
                    if existing.profile:
                        existing.profile.overall_risk_score = risk_score
                        existing.profile.average_lead_time_days = lead_time
                        existing.profile.max_monthly_capacity_units = capacity
                    cleansed += 1
                else:
                    new_sup_id = str(uuid.uuid4())
                    s = Supplier(
                        id=new_sup_id,
                        code=code,
                        name=name,
                        tier=SupplierTier.STANDARD,
                        status=SupplierStatus.ACTIVE,
                        country=country,
                        region=region,
                        currency="USD",
                    )
                    profile = SupplierProfile(
                        id=str(uuid.uuid4()),
                        supplier_id=new_sup_id,
                        overall_risk_score=risk_score,
                        average_lead_time_days=lead_time,
                        max_monthly_capacity_units=capacity,
                        available_monthly_capacity_units=int(capacity * 0.4),
                    )
                    session.add(s)
                    session.add(profile)
                    valid += 1

            except Exception as e:
                rejected += 1
                errors.append(f"Row {row_idx}: Parsing error - {str(e)}")

        await session.commit()
        return IngestionResponseSchema(
            status="SUCCESS" if rejected == 0 else "PARTIAL_SUCCESS",
            records_received=received,
            records_valid=valid,
            records_cleansed=cleansed,
            records_rejected=rejected,
            errors=errors,
            connector="CSV Supplier Catalog Ingestor",
        )

    async def ingest_json_prices(self, session: AsyncSession, json_data: List[Dict[str, Any]]) -> IngestionResponseSchema:
        """Parse and ingest JSON price updates."""
        received, valid, cleansed, rejected = 0, 0, 0, 0
        errors = []

        for idx, item in enumerate(json_data, start=1):
            received += 1
            try:
                sup_code = self.clean_text(item.get("supplier_code")).upper()
                sku = self.clean_text(item.get("product_sku")).upper()
                raw_price = float(item.get("unit_price", 0.0))
                currency = self.clean_text(item.get("currency", "USD")).upper()
                lead_time = max(1, int(float(item.get("lead_time_days", 14))))
                min_qty = max(1, int(float(item.get("min_quantity", 1))))

                if raw_price <= 0:
                    rejected += 1
                    errors.append(f"Item {idx}: Invalid non-positive price {raw_price}")
                    continue

                price_usd, _ = self.normalize_currency(raw_price, currency)

                sup_res = await session.execute(select(Supplier).where(Supplier.code == sup_code))
                supplier = sup_res.scalar_one_or_none()
                prod_res = await session.execute(select(Product).where(Product.sku == sku))
                product = prod_res.scalar_one_or_none()

                if not supplier or not product:
                    rejected += 1
                    errors.append(f"Item {idx}: Supplier '{sup_code}' or Product '{sku}' does not exist.")
                    continue

                existing_price = (
                    await session.execute(
                        select(SupplierPrice).where(
                            SupplierPrice.supplier_id == supplier.id,
                            SupplierPrice.product_id == product.id,
                        )
                    )
                ).scalar_one_or_none()

                if existing_price:
                    existing_price.unit_price = price_usd
                    existing_price.currency = "USD"
                    existing_price.lead_time_days = lead_time
                    existing_price.min_quantity = min_qty
                    cleansed += 1
                else:
                    sp = SupplierPrice(
                        id=str(uuid.uuid4()),
                        supplier_id=supplier.id,
                        product_id=product.id,
                        unit_price=price_usd,
                        currency="USD",
                        lead_time_days=lead_time,
                        min_quantity=min_qty,
                        effective_from=date.today(),
                        is_active=True,
                    )
                    session.add(sp)
                    valid += 1

            except Exception as e:
                rejected += 1
                errors.append(f"Item {idx}: Error processing item - {str(e)}")

        await session.commit()
        return IngestionResponseSchema(
            status="SUCCESS" if rejected == 0 else "PARTIAL_SUCCESS",
            records_received=received,
            records_valid=valid,
            records_cleansed=cleansed,
            records_rejected=rejected,
            errors=errors,
            connector="JSON Price Feed Ingestor",
        )

    async def ingest_webhook_event(self, session: AsyncSession, event_data: Dict[str, Any]) -> ExternalSignal:
        """Ingest real-time webhook signal event."""
        signal_id = str(uuid.uuid4())
        signal = ExternalSignal(
            id=signal_id,
            source=self.clean_text(event_data.get("source", "Webhook")),
            signal_type=self.clean_text(event_data.get("signal_type", "GENERIC_EVENT")),
            headline=self.clean_text(event_data.get("headline", "Signal Received")),
            raw_payload=event_data.get("payload", {}),
            confidence=self.clamp_value(float(event_data.get("confidence", 0.9)), 0.0, 1.0),
            country=self.clean_text(event_data.get("country", "")),
            is_processed=False,
        )
        session.add(signal)

        # Record Ingestion Audit Log
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action=AuditAction.EVENT_RECEIVED,
            actor_type="WEBHOOK",
            entity_type="EXTERNAL_SIGNAL",
            entity_id=signal_id,
            summary=f"Ingested event: {signal.headline} ({signal.signal_type})",
            metadata_json={"source": signal.source, "confidence": signal.confidence},
        )
        session.add(audit)
        await session.commit()
        await session.refresh(signal)
        return signal


ingestion_service = IngestionService()
