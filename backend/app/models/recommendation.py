"""Recommendation SQLAlchemy model."""

from typing import List, Optional, Dict, Any, TYPE_CHECKING
from datetime import datetime, timezone
from sqlalchemy import String, Float, ForeignKey, DateTime, JSON, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.disruption_event import DisruptionEvent
    from app.models.action import Action
    from app.models.audit_log import RFQMessage, AuditLog


class Recommendation(Base, UUIDMixin, TimestampMixin):
    """Constrained optimization allocation recommendation and grounded explanation."""
    __tablename__ = "recommendations"

    disruption_event_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("disruption_events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    score_breakdown_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    expected_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    expected_savings: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    explanation_text: Mapped[str] = mapped_column(Text, nullable=False)
    # Status: 'pending_review' | 'auto_approved' | 'approved' | 'rejected' | 'executed'
    status: Mapped[str] = mapped_column(String(50), default="pending_review", nullable=False, index=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    disruption_event: Mapped["DisruptionEvent"] = relationship("DisruptionEvent", back_populates="recommendations")
    actions: Mapped[List["Action"]] = relationship("Action", back_populates="recommendation", cascade="all, delete-orphan")
    rfq_messages: Mapped[List["RFQMessage"]] = relationship("RFQMessage", back_populates="recommendation", cascade="all, delete-orphan")
    audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="recommendation")
