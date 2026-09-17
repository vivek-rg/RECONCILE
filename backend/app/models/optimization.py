from enum import Enum
from typing import Optional, Dict, Any, List
from sqlalchemy import String, Float, Integer, Enum as SQLEnum, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class OptimizationStatus(str, Enum):
    PENDING = "PENDING"
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    FAILED = "FAILED"


class OptimizationRun(Base, TimestampMixin):
    __tablename__ = "optimization_runs"

    scenario_type: Mapped[str] = mapped_column(String(100), nullable=False) # 'PRICE_SHOCK', 'DISRUPTION', 'DEMAND_SURGE', 'CONCENTRATION'
    status: Mapped[OptimizationStatus] = mapped_column(SQLEnum(OptimizationStatus), default=OptimizationStatus.PENDING, nullable=False)
    solver_name: Mapped[str] = mapped_column(String(50), default="OR-Tools CBC/SCIP")
    solve_time_ms: Mapped[int] = mapped_column(Integer, default=0)
    
    # Objectives & Weights
    objective_value: Mapped[float] = mapped_column(Float, default=0.0)
    weights_applied: Mapped[Dict[str, float]] = mapped_column(JSON, default=dict)
    
    # Baselines & Comparison
    baseline_total_cost: Mapped[float] = mapped_column(Float, default=0.0)
    optimized_total_cost: Mapped[float] = mapped_column(Float, default=0.0)
    cost_savings: Mapped[float] = mapped_column(Float, default=0.0)
    cost_savings_pct: Mapped[float] = mapped_column(Float, default=0.0)
    
    baseline_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    optimized_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    risk_reduction_pct: Mapped[float] = mapped_column(Float, default=0.0)
    
    baseline_avg_lead_time_days: Mapped[float] = mapped_column(Float, default=0.0)
    optimized_avg_lead_time_days: Mapped[float] = mapped_column(Float, default=0.0)

    constraints_summary: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    parameters: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)

    results: Mapped[List["OptimizationResult"]] = relationship("OptimizationResult", back_populates="run", cascade="all, delete-orphan")


class OptimizationResult(Base, TimestampMixin):
    """Detailed allocation per supplier-product pair."""
    __tablename__ = "optimization_results"

    run_id: Mapped[str] = mapped_column(String(36), ForeignKey("optimization_runs.id", ondelete="CASCADE"), index=True, nullable=False)
    supplier_id: Mapped[str] = mapped_column(String(36), ForeignKey("suppliers.id"), index=True, nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), index=True, nullable=False)
    
    current_allocation_pct: Mapped[float] = mapped_column(Float, default=0.0)
    recommended_allocation_pct: Mapped[float] = mapped_column(Float, nullable=False)
    
    current_quantity: Mapped[int] = mapped_column(Integer, default=0)
    recommended_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    
    unit_cost: Mapped[float] = mapped_column(Float, nullable=False)
    total_allocated_cost: Mapped[float] = mapped_column(Float, nullable=False)
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False)
    supplier_risk_score: Mapped[float] = mapped_column(Float, nullable=False)

    run: Mapped["OptimizationRun"] = relationship("OptimizationRun", back_populates="results")
    supplier: Mapped["Supplier"] = relationship("Supplier")
    product: Mapped["Product"] = relationship("Product")
