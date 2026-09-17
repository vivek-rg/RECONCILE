from enum import Enum
from typing import Optional, Dict, Any
from sqlalchemy import String, Float, Enum as SQLEnum, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin


class OpportunityType(str, Enum):
    COST_SAVING = "COST_SAVING"
    SUPPLIER_SWITCH = "SUPPLIER_SWITCH"
    ORDER_CONSOLIDATION = "ORDER_CONSOLIDATION"
    INVENTORY_OPTIMIZATION = "INVENTORY_OPTIMIZATION"
    DIVERSIFICATION = "DIVERSIFICATION"
    VOLUME_DISCOUNT = "VOLUME_DISCOUNT"


class OpportunityStatus(str, Enum):
    IDENTIFIED = "IDENTIFIED"
    ANALYZING = "ANALYZING"
    RECOMMENDED = "RECOMMENDED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


class Opportunity(Base, TimestampMixin):
    __tablename__ = "opportunities"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[OpportunityType] = mapped_column(SQLEnum(OpportunityType), nullable=False)
    status: Mapped[OpportunityStatus] = mapped_column(SQLEnum(OpportunityStatus), default=OpportunityStatus.IDENTIFIED, nullable=False)
    
    estimated_annual_savings: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.85, nullable=False)  # 0.0 to 1.0
    implementation_effort: Mapped[str] = mapped_column(String(50), default="LOW")         # LOW, MEDIUM, HIGH
    
    primary_supplier_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("suppliers.id"), nullable=True)
    target_supplier_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("suppliers.id"), nullable=True)
    product_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("products.id"), nullable=True)
    
    description: Mapped[str] = mapped_column(Text, nullable=False)
    risk_tradeoff_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, default=dict)
