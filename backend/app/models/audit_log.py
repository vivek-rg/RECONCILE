"""AuditLog and RFQMessage SQLAlchemy models."""

from typing import Optional, Dict, Any, TYPE_CHECKING
from datetime import datetime, timezone
from sqlalchemy import String, Float, ForeignKey, DateTime, JSON, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.disruption_event import DisruptionEvent
    from app.models.recommendation import Recommendation
    from app.models.supplier import Supplier


class AuditLog(Base, UUIDMixin, TimestampMixin):
    """Immutable audit trail of policy evaluations, state transitions, and actor actions."""
    __tablename__ = "audit_log"

    event_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("disruption_events.id", ondelete="SET NULL"), nullable=True, index=True
    )
    recommendation_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("recommendations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("actions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    actor: Mapped[str] = mapped_column(String(100), default="SYSTEM", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    # Relationships
    disruption_event: Mapped[Optional["DisruptionEvent"]] = relationship("DisruptionEvent", back_populates="audit_logs")
    recommendation: Mapped[Optional["Recommendation"]] = relationship("Recommendation", back_populates="audit_logs")


class RFQMessage(Base, UUIDMixin, TimestampMixin):
    """RFQ dispatch message, vendor response, and structured LLM extraction."""
    __tablename__ = "rfq_messages"

    recommendation_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Channel: 'whatsapp' | 'email' | 'manual'
    channel: Mapped[str] = mapped_column(String(50), default="whatsapp", nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    reply_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reply_parsed_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    reply_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    # Provenance: 'real' | 'simulated_reply'
    data_provenance: Mapped[str] = mapped_column(String(50), default="real", nullable=False)

    # Relationships
    recommendation: Mapped["Recommendation"] = relationship("Recommendation", back_populates="rfq_messages")
    supplier: Mapped["Supplier"] = relationship("Supplier")
