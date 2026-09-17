from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from app.models.optimization import OptimizationStatus


class ObjectiveWeightsSchema(BaseModel):
    cost_weight: float = Field(0.40, ge=0.0, le=1.0, description="Weight for minimizing total procurement cost")
    risk_weight: float = Field(0.30, ge=0.0, le=1.0, description="Weight for minimizing supplier network risk")
    lead_time_weight: float = Field(0.15, ge=0.0, le=1.0, description="Weight for minimizing weighted lead time")
    reliability_weight: float = Field(0.15, ge=0.0, le=1.0, description="Weight for maximizing OTIF reliability")


class OptimizationConstraintsSchema(BaseModel):
    max_supplier_allocation_pct: float = Field(65.0, ge=10.0, le=100.0, description="Max % of demand allocated to a single supplier")
    min_suppliers_per_critical_sku: int = Field(2, ge=1, le=5, description="Enforce multi-sourcing on critical components")
    enforce_moq: bool = Field(True, description="Enforce Minimum Order Quantity binary constraints")
    allow_backup_suppliers: bool = Field(True, description="Include Tier 3/Backup suppliers in feasible set")
    disrupted_supplier_codes: List[str] = Field(default_factory=list, description="Suppliers to exclude / zero out capacity")
    price_overrides: Dict[str, Dict[str, float]] = Field(default_factory=dict, description="Custom prices e.g. {'SUP-001': {'MCU-32X-PRO': 16.50}}")


class OptimizationRequestSchema(BaseModel):
    scenario_type: str = Field("GENERAL_OPTIMIZATION", description="'PRICE_SHOCK', 'DISRUPTION', 'DEMAND_SURGE', 'CONCENTRATION', 'GENERAL_OPTIMIZATION'")
    product_skus: Optional[List[str]] = Field(None, description="List of SKUs to optimize (None = all active products)")
    planning_horizon_days: int = Field(30, ge=7, le=180)
    weights: ObjectiveWeightsSchema = Field(default_factory=ObjectiveWeightsSchema)
    constraints: OptimizationConstraintsSchema = Field(default_factory=OptimizationConstraintsSchema)


class SupplierAllocationItemSchema(BaseModel):
    supplier_id: str
    supplier_code: str
    supplier_name: str
    product_sku: str
    product_name: str
    
    current_allocation_pct: float
    recommended_allocation_pct: float
    current_quantity: int
    recommended_quantity: int
    
    unit_cost_usd: float
    total_cost_usd: float
    lead_time_days: int
    supplier_risk_score: float
    is_active_in_solution: bool


class StrategyComparisonMetricsSchema(BaseModel):
    total_cost_usd: float
    total_volume_units: int
    weighted_average_risk_score: float
    weighted_average_lead_time_days: float
    weighted_average_reliability_pct: float
    active_suppliers_count: int


class StrategyComparisonSchema(BaseModel):
    current_strategy: StrategyComparisonMetricsSchema
    optimized_strategy: StrategyComparisonMetricsSchema
    cost_savings_usd: float
    cost_savings_pct: float
    risk_reduction_points: float
    risk_reduction_pct: float
    lead_time_delta_days: float
    summary_verdict: str


class OptimizationRunResponseSchema(BaseModel):
    run_id: str
    scenario_type: str
    status: OptimizationStatus
    solver_name: str
    solve_time_ms: int
    objective_value: float
    
    comparison: StrategyComparisonSchema
    allocations: List[SupplierAllocationItemSchema]
    constraints_summary: Dict[str, Any]
    created_at: datetime
