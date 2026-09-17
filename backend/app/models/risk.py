from enum import Enum
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import String, Float, Boolean, DateTime, Enum as SQLEnum, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class RiskCategory(str, Enum):
    SUPPLIER_DISRUPTION = "SUPPLIER_DISRUPTION"
    PRICE_VOLATILITY = "PRICE_VOLATILITY"
    CAPACITY_CONSTRAINT = "CAPACITY_CONSTRAINT"
    DELIVERY_DELAY = "DELIVERY_DELAY"
    GEOPOLITICAL = "GEOPOLITICAL"
    WEATHER_NATURAL = "WEATHER_NATURAL"
    SINGLE_SOURCE_CONCENTRATION = "SINGLE_SOURCE_CONCENTRATION"
    FINANCIAL_DISTRESS = "FINANCIAL_DISTRESS"
    QUALITY_SPIKE = "QUALITY_SPIKE"


class RiskSeverity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class RiskStatus(str, Enum):
    DETECTED = "DETECTED"
    EVALUATING = "EVALUATING"
    MITIGATING = "MITIGATING"
    RESOLVED = "RESOLVED"
    IGNORED = "IGNORED"


class RiskEvent(Base, TimestampMixin):
    __tablename__ = "risk_events"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[RiskCategory] = mapped_column(SQLEnum(RiskCategory), nullable=False)
    severity: Mapped[RiskSeverity] = mapped_column(SQLEnum(RiskSeverity), default=RiskSeverity.MEDIUM, nullable=False)
    status: Mapped[RiskStatus] = mapped_column(SQLEnum(RiskStatus), default=RiskStatus.DETECTED, nullable=False)
    
    probability_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)  # 0.0 to 1.0
    impact_score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)       # 0 to 100
    composite_risk_score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    
    supplier_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("suppliers.id"), nullable=True)
    product_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("products.id"), nullable=True)
    location_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("locations.id"), nullable=True)
    
    description: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    affected_entities: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, default=dict)
    
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class RiskScore(Base, TimestampMixin):
    __tablename__ = "risk_scores"

    entity_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)  # 'SUPPLIER', 'PRODUCT', 'NETWORK'
    entity_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)  # 0 to 100
    disruption_risk: Mapped[float] = mapped_column(Float, default=0.0)
    financial_risk: Mapped[float] = mapped_column(Float, default=0.0)
    geopolitical_risk: Mapped[float] = mapped_column(Float, default=0.0)
    concentration_risk: Mapped[float] = mapped_column(Float, default=0.0)
    lead_time_risk: Mapped[float] = mapped_column(Float, default=0.0)
    
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, default=dict)
    calculated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class ExternalSignal(Base, TimestampMixin):
    __tablename__ = "external_signals"

    source: Mapped[str] = mapped_column(String(100), nullable=False)  # 'Weather', 'Commodity', 'Port', 'News'
    signal_type: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    headline: Mapped[str] = mapped_column(String(255), nullable=False)
    raw_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    confidence: Mapped[float] = mapped_column(Float, default=0.9)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    port_or_region: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)
