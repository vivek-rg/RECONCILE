from typing import Optional, Dict, Any, List
from sqlalchemy import String, Float, Integer, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin


class ImpactAnalysis(Base, TimestampMixin):
    __tablename__ = "impact_analyses"

    trigger_event_type: Mapped[str] = mapped_column(String(100), nullable=False)  # 'PRICE_SHOCK', 'DISRUPTION', 'DEMAND_SURGE', 'CONCENTRATION'
    trigger_reference_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Traceable Impact Metrics
    projected_additional_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    projected_cost_change_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    affected_purchase_orders_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    affected_products_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    affected_suppliers_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    inventory_days_of_supply_delta: Mapped[float] = mapped_column(Float, default=0.0)
    service_level_impact_pct: Mapped[float] = mapped_column(Float, default=0.0)
    projected_lead_time_delay_days: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Structured breakdown of affected items, alternative suppliers, and calculations
    impact_breakdown: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    traceability_log: Mapped[List[str]] = mapped_column(JSON, default=list)
    summary_narrative: Mapped[str] = mapped_column(Text, nullable=False)
