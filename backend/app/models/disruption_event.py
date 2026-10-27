"""DisruptionEvent SQLAlchemy model matching Supabase enterprise schema."""

from typing import List, Optional, Dict, Any, TYPE_CHECKING
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, JSON, ForeignKey, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin

if TYPE_CHECKING:
    from app.models.recommendation import Recommendation
    from app.models.audit_log import AuditLog
    from app.models.purchase_order import PurchaseOrder

JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


class DisruptionEvent(Base, UUIDMixin):
    """External or internal trigger event (severe weather, price shock, shipment delay, demand surge)."""
    __tablename__ = "disruption_events"

    title: Mapped[str] = mapped_column(String(255), default="Supply Chain Disruption Alert", nullable=False)
    # event_type: 'price_shock' | 'disruption' | 'demand_surge' | 'capacity_shortage' | 'lead_time_spike' | 'logistics_hike' | 'new_supplier'
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # severity: 'critical' | 'high' | 'medium' | 'low'
    severity: Mapped[str] = mapped_column(String(50), default="high", nullable=False)
    affected_components: Mapped[List[Any]] = mapped_column(JSON_TYPE, default=list)
    parameters: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=dict)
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

    @source.setter
    def source(self, value: str):
        params = dict(self.parameters or {})
        params["source"] = value
        self.parameters = params

    @property
    def detected_at(self) -> datetime:
        return self.created_at

    @detected_at.setter
    def detected_at(self, value: datetime):
        self.created_at = value

    @property
    def data_provenance(self) -> str:
        return (self.parameters or {}).get("data_provenance", "synthetic")

    @data_provenance.setter
    def data_provenance(self, value: str):
        params = dict(self.parameters or {})
        params["data_provenance"] = value
        self.parameters = params

    @property
    def location_lat(self) -> Optional[float]:
        return (self.parameters or {}).get("lat")

    @location_lat.setter
    def location_lat(self, value: Optional[float]):
        params = dict(self.parameters or {})
        params["lat"] = value
        self.parameters = params

    @property
    def location_lng(self) -> Optional[float]:
        return (self.parameters or {}).get("lng")

    @location_lng.setter
    def location_lng(self, value: Optional[float]):
        params = dict(self.parameters or {})
        params["lng"] = value
        self.parameters = params

    @property
    def radius_km(self) -> float:
        return (self.parameters or {}).get("radius_km", 100.0)

    @radius_km.setter
    def radius_km(self, value: float):
        params = dict(self.parameters or {})
        params["radius_km"] = value
        self.parameters = params

    @property
    def raw_payload_json(self) -> Dict[str, Any]:
        return self.parameters or {}

    @raw_payload_json.setter
    def raw_payload_json(self, value: Dict[str, Any]):
        params = dict(self.parameters or {})
        if isinstance(value, dict):
            params.update(value)
        self.parameters = params

    @property
    def updated_at(self) -> datetime:
        return self.created_at

    @updated_at.setter
    def updated_at(self, value: datetime):
        pass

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
        Uuid(as_uuid=False), ForeignKey("disruption_events.id", ondelete="CASCADE"), nullable=True, index=True
    )
    purchase_order_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=True, index=True
    )
    impact_value: Mapped[float] = mapped_column(default=0.0)
    status: Mapped[str] = mapped_column(String(50), default="identified")
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    disruption_event: Mapped[Optional["DisruptionEvent"]] = relationship("DisruptionEvent", back_populates="affected_orders")
    purchase_order: Mapped[Optional["PurchaseOrder"]] = relationship("PurchaseOrder", back_populates="affected_records")

