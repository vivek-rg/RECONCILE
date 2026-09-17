from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class PriceShockAnalysisRequest(BaseModel):
    supplier_code: str
    price_increase_pct: float = Field(..., ge=0.5, le=300.0, description="Price increase percentage e.g. 15.0")
    duration_months: int = Field(12, ge=1, le=36)
    affected_sku: Optional[str] = None  # None implies all products supplied by this vendor


class DisruptionAnalysisRequest(BaseModel):
    supplier_code: str
    capacity_drop_pct: float = Field(100.0, ge=1.0, le=100.0, description="Percentage of supplier capacity lost")
    duration_days: int = Field(30, ge=1, le=365)
    disruption_reason: Optional[str] = "Facility Shutdown / Regional Event"


class ConcentrationAnalysisRequest(BaseModel):
    supplier_code: str
    max_target_allocation_pct: float = Field(50.0, ge=10.0, le=90.0)


class DemandSurgeImpactRequest(BaseModel):
    product_sku: str
    surge_pct: float = Field(..., ge=5.0, le=500.0)
    duration_days: int = Field(30, ge=7, le=180)


class AffectedOrderItemSchema(BaseModel):
    po_number: str
    order_date: str
    original_amount_usd: float
    projected_additional_cost_usd: float
    new_total_amount_usd: float


class AffectedProductItemSchema(BaseModel):
    product_sku: str
    product_name: str
    standard_cost: float
    current_unit_price: float
    projected_unit_price: float
    annual_demand_units: int
    projected_annual_cost_increase_usd: float
    available_alternatives_count: int


class ImpactAnalysisResultSchema(BaseModel):
    analysis_id: str
    trigger_event_type: str  # 'PRICE_SHOCK', 'DISRUPTION', 'DEMAND_SURGE', 'CONCENTRATION'
    trigger_reference_id: Optional[str] = None
    supplier_code: Optional[str] = None
    supplier_name: Optional[str] = None
    
    # Financial Impact
    projected_additional_cost: float
    projected_cost_change_pct: float
    open_po_cost_delta_usd: float
    
    # Operational & Inventory Impact
    affected_purchase_orders_count: int
    affected_products_count: int
    affected_suppliers_count: int
    inventory_days_of_supply_delta: float
    service_level_impact_pct: float
    projected_lead_time_delay_days: float
    
    # Traceability & Details
    summary_narrative: str
    affected_orders: List[AffectedOrderItemSchema] = Field(default_factory=list)
    affected_products: List[AffectedProductItemSchema] = Field(default_factory=list)
    impact_breakdown: Dict[str, Any] = Field(default_factory=dict)
    traceability_log: List[str] = Field(default_factory=list)
    created_at: datetime
