from enum import Enum
from typing import Optional, Dict, Any, List
from sqlalchemy import String, Float, Integer, Boolean, Enum as SQLEnum, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class RecommendationScenario(str, Enum):
    PRICE_SHOCK = "PRICE_SHOCK"
    SUPPLIER_DISRUPTION = "SUPPLIER_DISRUPTION"
    DEMAND_SURGE = "DEMAND_SURGE"
    SUPPLIER_CONCENTRATION = "SUPPLIER_CONCENTRATION"


class RecommendationStatus(str, Enum):
    PROPOSED = "PROPOSED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTED = "EXECUTED"
    EXPIRED = "EXPIRED"


class Recommendation(Base, TimestampMixin):
    __tablename__ = "recommendations"

    scenario: Mapped[RecommendationScenario] = mapped_column(SQLEnum(RecommendationScenario), nullable=False)
    status: Mapped[RecommendationStatus] = mapped_column(SQLEnum(RecommendationStatus), default=RecommendationStatus.PROPOSED, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Event & Affected scope
    trigger_event: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    affected_entities: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    
    # Strategy summaries
    current_strategy_summary: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_strategy_summary: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Metrics
    estimated_cost_delta: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_savings: Mapped[float] = mapped_column(Float, default=0.0)
    risk_score_delta: Mapped[float] = mapped_column(Float, default=0.0)
    service_level_delta: Mapped[float] = mapped_column(Float, default=0.0)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.90)
    
    # Reasoning & LLM output (strictly grounded on backend facts)
    reasoning_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    constraints_considered: Mapped[List[str]] = mapped_column(JSON, default=list)
    
    # Linked Run / Impact
    optimization_run_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("optimization_runs.id"), nullable=True)
    impact_analysis_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("impact_analyses.id"), nullable=True)
    
    # Policy Evaluation Link
    policy_evaluation_status: Mapped[str] = mapped_column(String(50), default="REQUIRES_APPROVAL")  # AUTO_ELIGIBLE, REQUIRES_APPROVAL, BLOCKED
    
    alternatives: Mapped[List["RecommendationAlternative"]] = relationship("RecommendationAlternative", back_populates="recommendation", cascade="all, delete-orphan")


class RecommendationAlternative(Base, TimestampMixin):
    __tablename__ = "recommendation_alternatives"

    recommendation_id: Mapped[str] = mapped_column(String(36), ForeignKey("recommendations.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    
    estimated_cost: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_savings: Mapped[float] = mapped_column(Float, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=14)
    tradeoff_summary: Mapped[str] = mapped_column(Text, nullable=False)
    is_selected: Mapped[bool] = mapped_column(Boolean, default=False)

    recommendation: Mapped["Recommendation"] = relationship("Recommendation", back_populates="alternatives")
