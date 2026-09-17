from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy import String, Float, Integer, Boolean, DateTime, Enum as SQLEnum, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin


class AuditAction(str, Enum):
    EVENT_RECEIVED = "EVENT_RECEIVED"
    RISK_DETECTED = "RISK_DETECTED"
    OPPORTUNITY_IDENTIFIED = "OPPORTUNITY_IDENTIFIED"
    OPTIMIZATION_SOLVED = "OPTIMIZATION_SOLVED"
    RECOMMENDATION_GENERATED = "RECOMMENDATION_GENERATED"
    POLICY_EVALUATED = "POLICY_EVALUATED"
    APPROVAL_DECIDED = "APPROVAL_DECIDED"
    EXECUTION_TRIGGERED = "EXECUTION_TRIGGERED"
    EXECUTION_COMPLETED = "EXECUTION_COMPLETED"
    OUTCOME_RECORDED = "OUTCOME_RECORDED"
    FEEDBACK_CAPTURED = "FEEDBACK_CAPTURED"


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    action: Mapped[AuditAction] = mapped_column(SQLEnum(AuditAction), index=True, nullable=False)
    actor_type: Mapped[str] = mapped_column(String(50), default="SYSTEM") # 'SYSTEM', 'AGENT:DataAgent', 'USER:user_id'
    actor_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    entity_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    state_before: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, default=dict)
    state_after: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, default=dict)
    metadata_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True, nullable=False)


class Outcome(Base, TimestampMixin):
    """Predicted vs Actual Outcome tracker."""
    __tablename__ = "outcomes"

    recommendation_id: Mapped[str] = mapped_column(String(36), ForeignKey("recommendations.id"), index=True, nullable=False)
    execution_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("executions.id"), nullable=True)
    
    # Financials
    predicted_savings: Mapped[float] = mapped_column(Float, default=0.0)
    actual_savings: Mapped[float] = mapped_column(Float, default=0.0)
    savings_variance: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Risk
    predicted_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    actual_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Service Level & Delivery
    predicted_service_level: Mapped[float] = mapped_column(Float, default=95.0)
    actual_service_level: Mapped[float] = mapped_column(Float, default=95.0)
    actual_otif_pct: Mapped[float] = mapped_column(Float, default=95.0)
    
    cycle_time_hours: Mapped[float] = mapped_column(Float, default=1.0)
    realized_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Feedback(Base, TimestampMixin):
    """Model / Parameter feedback loop."""
    __tablename__ = "feedback"

    recommendation_id: Mapped[str] = mapped_column(String(36), ForeignKey("recommendations.id"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, default=5)  # 1 to 5 scale
    feedback_text: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_model_adjustment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by_admin: Mapped[bool] = mapped_column(Boolean, default=False)
