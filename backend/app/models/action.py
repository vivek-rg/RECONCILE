"""Action SQLAlchemy model for tracking human and auto approvals."""

from typing import Optional, Dict, Any, TYPE_CHECKING
from datetime import datetime, timezone
from sqlalchemy import String, ForeignKey, DateTime, JSON, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.recommendation import Recommendation


class Action(Base, UUIDMixin, TimestampMixin):
    """Execution status and approval sign-off record."""
    __tablename__ = "actions"

    recommendation_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Status: 'pending' | 'approved' | 'rejected' | 'auto_approved' | 'executed' | 'failed'
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)
    approved_by: Mapped[str] = mapped_column(String(100), default="SYSTEM_AUTO_POLICY", nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    result_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    # Relationships
    recommendation: Mapped["Recommendation"] = relationship("Recommendation", back_populates="actions")
