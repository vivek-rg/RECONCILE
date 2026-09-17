from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import datetime
from sqlalchemy import String, Float, Integer, Boolean, DateTime, Enum as SQLEnum, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class ApprovalDecision(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    MODIFIED = "MODIFIED"


class ExecutionActionType(str, Enum):
    RFQ_GENERATION = "RFQ_GENERATION"
    PO_CREATION = "PO_CREATION"
    PO_UPDATE = "PO_UPDATE"
    PO_CANCELLATION = "PO_CANCELLATION"
    INVENTORY_REPLENISHMENT = "INVENTORY_REPLENISHMENT"
    INVENTORY_TRANSFER = "INVENTORY_TRANSFER"
    SHIPMENT_REROUTE = "SHIPMENT_REROUTE"
    EXPEDITE_REQUEST = "EXPEDITE_REQUEST"
    SUPPLIER_COMMUNICATION = "SUPPLIER_COMMUNICATION"


class ExecutionStatus(str, Enum):
    QUEUED = "QUEUED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    ROLLED_BACK = "ROLLED_BACK"


class Approval(Base, TimestampMixin):
    __tablename__ = "approvals"

    recommendation_id: Mapped[str] = mapped_column(String(36), ForeignKey("recommendations.id"), index=True, nullable=False)
    approver_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    decision: Mapped[ApprovalDecision] = mapped_column(SQLEnum(ApprovalDecision), default=ApprovalDecision.PENDING, nullable=False)
    
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    modifications_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, default=dict)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class Execution(Base, TimestampMixin):
    """Simulated enterprise execution batch."""
    __tablename__ = "executions"

    recommendation_id: Mapped[str] = mapped_column(String(36), ForeignKey("recommendations.id"), index=True, nullable=False)
    approval_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("approvals.id"), nullable=True)
    
    status: Mapped[ExecutionStatus] = mapped_column(SQLEnum(ExecutionStatus), default=ExecutionStatus.QUEUED, nullable=False)
    execution_connector: Mapped[str] = mapped_column(String(100), default="Simulated ERP Connector")
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    items: Mapped[List["ExecutionItem"]] = relationship("ExecutionItem", back_populates="execution", cascade="all, delete-orphan")


class ExecutionItem(Base, TimestampMixin):
    """Individual action item within an execution workflow."""
    __tablename__ = "execution_items"

    execution_id: Mapped[str] = mapped_column(String(36), ForeignKey("executions.id", ondelete="CASCADE"), index=True, nullable=False)
    action_type: Mapped[ExecutionActionType] = mapped_column(SQLEnum(ExecutionActionType), nullable=False)
    target_entity_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'PURCHASE_ORDER', 'RFQ', 'INVENTORY', etc.
    target_entity_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    action_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    response_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[ExecutionStatus] = mapped_column(SQLEnum(ExecutionStatus), default=ExecutionStatus.QUEUED, nullable=False)

    execution: Mapped["Execution"] = relationship("Execution", back_populates="items")
