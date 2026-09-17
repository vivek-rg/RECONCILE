"""DisruptionEvent and AffectedOrder SQLAlchemy models."""

from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy import String, Float, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin


class DisruptionEvent(Base, UUIDMixin, TimestampMixin):
    """External or internal trigger event (severe weather, price shock, shipment delay, demand surge)."""
    __tablename__ = "disruption_events"

    # Type: 'disruption' | 'price_shock' | 'shipment_delay' | 'demand_surge'
    type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # Severity: 'low' | 'medium' | 'high' | 'critical'
    severity: Mapped[str] = mapped_column(String(50), default="medium", nullable=False)
    # Source: 'open_meteo' | 'feed' | 'webhook' | 'manual'
    source: Mapped[str] = mapped_column(String(100), default="manual", nullable=False)
    location_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_lng: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    radius_km: Mapped[Optional[float]] = mapped_column(Float, default=100.0, nullable=True)
    raw_payload_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    # Provenance: 'real' | 'synthetic' | 'simulated'
    data_provenance: Mapped[str] = mapped_column(String(50), default="synthetic", nullable=False)

    # Relationships
    affected_orders: Mapped[List["AffectedOrder"]] = relationship(
        "AffectedOrder", back_populates="disruption_event", cascade="all, delete-orphan"
    )
    recommendations: Mapped[List["Recommendation"]] = relationship(
        "Recommendation", back_populates="disruption_event", cascade="all, delete-orphan"
    )
    audit_logs: Mapped[List["AuditLog"]] = relationship(
        "AuditLog", back_populates="disruption_event"
    )


class AffectedOrder(Base, UUIDMixin, TimestampMixin):
    """Link between a disruption event and specific impacted Purchase Orders."""
    __tablename__ = "affected_orders"

    disruption_event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("disruption_events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    purchase_order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    impact_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    # Status: 'identified' | 'mitigating' | 'resolved'
    status: Mapped[str] = mapped_column(String(50), default="identified", nullable=False)

    # Relationships
    disruption_event: Mapped["DisruptionEvent"] = relationship("DisruptionEvent", back_populates="affected_orders")
    purchase_order: Mapped["PurchaseOrder"] = relationship("PurchaseOrder", back_populates="affected_records")
