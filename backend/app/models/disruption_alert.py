"""SQLAlchemy models for Supplier Disruption Monitoring and Alert Lifecycle.

Maps to Supabase PostgreSQL:
- supplier_disruption_alerts: First-class alert lifecycle, baseline deviation, and deduplication
- monitoring_source_configs: Telemetry source health, refresh tracking, and connection status
"""

import uuid
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
from sqlalchemy import (
    String,
    Float,
    Integer,
    Boolean,
    ForeignKey,
    DateTime,
    Numeric,
    Text,
    JSON,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin

JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


class SupplierDisruptionAlert(Base, UUIDMixin, TimestampMixin):
    """Authoritative supplier disruption and risk alert record."""
    __tablename__ = "supplier_disruption_alerts"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    alert_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    alert_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(50), default="medium", nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="open", nullable=False, index=True)
    data_provenance: Mapped[str] = mapped_column(String(50), default="internal_signal", nullable=False)
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Numeric(4, 2), default=0.90, nullable=False)

    supplier_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("supplier_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    component_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("components.id", ondelete="SET NULL"), nullable=True, index=True
    )
    disruption_event_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("disruption_events.id", ondelete="SET NULL"), nullable=True
    )

    baseline_value: Mapped[Optional[float]] = mapped_column(Numeric(14, 2), nullable=True)
    observed_value: Mapped[Optional[float]] = mapped_column(Numeric(14, 2), nullable=True)
    deviation_percent: Mapped[Optional[float]] = mapped_column(Numeric(8, 2), nullable=True)
    metric_unit: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    affected_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    financial_exposure: Mapped[float] = mapped_column(Numeric(14, 2), default=0.00, nullable=False)

    evidence_text: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    recommended_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    alternative_suppliers_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)

    assigned_to: Mapped[Optional[str]] = mapped_column(String(150), default="Strategic Sourcing Team", nullable=True)
    acknowledged_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    occurrence_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    delivery_status: Mapped[str] = mapped_column(String(50), default="in_app_logged", nullable=False)
    first_detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    last_detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class MonitoringSourceConfig(Base, UUIDMixin, TimestampMixin):
    """Telemetry and intelligence source configuration with health metrics."""
    __tablename__ = "monitoring_source_configs"

    source_key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="operational", nullable=False)
    is_connected: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    endpoint_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    refresh_interval_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    retry_limit: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    rate_limit_rpm: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    last_attempt_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_successful_refresh: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    signals_ingested_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    settings_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
