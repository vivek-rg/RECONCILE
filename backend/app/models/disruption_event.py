"""DisruptionEvent SQLAlchemy model matching Supabase enterprise schema."""

from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin

JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


class DisruptionEvent(Base, UUIDMixin):
    """External or internal trigger event (severe weather, price shock, shipment delay, demand surge)."""
    __tablename__ = "disruption_events"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    # event_type: 'price_shock' | 'disruption' | 'demand_surge' | 'capacity_shortage' | 'lead_time_spike' | 'logistics_hike' | 'new_supplier'
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # severity: 'critical' | 'high' | 'medium' | 'low'
    severity: Mapped[str] = mapped_column(String(50), default="high", nullable=False)
    affected_components: Mapped[List[Any]] = mapped_column(JSON_TYPE, default=list)
    parameters: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    # status: 'active' | 'mitigated' | 'resolved' | 'simulated'
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    @property
    def type(self) -> str:
        return self.event_type

    @type.setter
    def type(self, value: str):
        self.event_type = value

    @property
    def source(self) -> str:
        return (self.parameters or {}).get("source", "telemetry_feed")

    @property
    def detected_at(self) -> datetime:
        return self.created_at

    @property
    def data_provenance(self) -> str:
        return (self.parameters or {}).get("data_provenance", "synthetic")

    @property
    def location_lat(self) -> Optional[float]:
        return (self.parameters or {}).get("lat")

    @property
    def location_lng(self) -> Optional[float]:
        return (self.parameters or {}).get("lng")

    @property
    def radius_km(self) -> float:
        return (self.parameters or {}).get("radius_km", 100.0)

    @property
    def raw_payload_json(self) -> Dict[str, Any]:
        return self.parameters or {}

    @property
    def updated_at(self) -> datetime:
        return self.created_at

    # Bidirectional relationships
    affected_orders: Mapped[List["AffectedOrder"]] = relationship(
        "AffectedOrder", back_populates="disruption_event", cascade="all, delete-orphan"
    )
    recommendations: Mapped[List["Recommendation"]] = relationship(
        "Recommendation", back_populates="disruption_event", cascade="all, delete-orphan"
    )
    audit_logs: Mapped[List["AuditLog"]] = relationship(
        "AuditLog", back_populates="disruption_event"
    )


class AffectedOrder(Base, UUIDMixin):
    """Compatibility model for affected orders."""
    __tablename__ = "affected_orders"

    disruption_event_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("disruption_events.id", ondelete="CASCADE"), nullable=True, index=True
    )
    purchase_order_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=True, index=True
    )
    impact_value: Mapped[float] = mapped_column(default=0.0)
    status: Mapped[str] = mapped_column(String(50), default="identified")
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    disruption_event: Mapped[Optional["DisruptionEvent"]] = relationship("DisruptionEvent", back_populates="affected_orders")
    purchase_order: Mapped[Optional["PurchaseOrder"]] = relationship("PurchaseOrder", back_populates="affected_records")

