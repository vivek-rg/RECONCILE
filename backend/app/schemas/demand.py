from typing import List, Optional, Dict, Any
from datetime import date, datetime
from pydantic import BaseModel, Field


class DemandHistoryPointSchema(BaseModel):
    date: date
    quantity_demanded: int
    quantity_fulfilled: int
    lost_sales_quantity: int


class DemandStatsSchema(BaseModel):
    product_sku: str
    product_name: str
    historical_days_analyzed: int
    total_volume_demanded: int
    daily_average_demand: float
    daily_demand_std_dev: float
    coefficient_of_variation: float  # CV = std_dev / mean
    demand_pattern: str              # 'SMOOTH', 'ERRATIC', 'LUMPY', 'INTERMITTENT'


class ForecastPointSchema(BaseModel):
    forecast_date: date
    forecasted_quantity: float
    confidence_lower_bound: float
    confidence_upper_bound: float


class ProductForecastResponseSchema(BaseModel):
    product_sku: str
    product_name: str
    model_version: str
    forecast_horizon_days: int
    baseline_stats: DemandStatsSchema
    forecast_points: List[ForecastPointSchema]
    total_projected_demand: float


class InventoryHealthItemSchema(BaseModel):
    product_sku: str
    product_name: str
    category_name: str
    is_critical: bool
    quantity_on_hand: int
    quantity_reserved: int
    available_quantity: int
    quantity_on_order: int
    daily_demand_rate: float
    days_of_supply: float
    calculated_safety_stock: int
    calculated_reorder_point: int
    current_safety_stock: int
    current_reorder_point: int
    stock_status: str              # 'HEALTHY', 'LOW_STOCK', 'CRITICAL_SHORTAGE', 'EXCESS'
    projected_runout_days: float
    projected_stockout_date: Optional[date] = None


class InventoryHealthSummarySchema(BaseModel):
    total_skus: int
    healthy_skus_count: int
    low_stock_skus_count: int
    critical_shortage_skus_count: int
    excess_stock_skus_count: int
    average_days_of_supply: float
    total_inventory_value_usd: float
    items: List[InventoryHealthItemSchema]


class ShortageAlertSchema(BaseModel):
    product_sku: str
    product_name: str
    is_critical: bool
    current_available_stock: int
    daily_consumption_rate: float
    days_until_stockout: float
    projected_stockout_date: date
    shortfall_units_projected: int
    primary_supplier_code: Optional[str] = None
    primary_supplier_lead_time_days: int
    emergency_reorder_required: bool


class DemandSurgeSimulationRequest(BaseModel):
    product_sku: str
    surge_percentage: float = Field(..., ge=1.0, le=500.0, description="e.g. 50.0 for 50% surge")
    duration_days: int = Field(30, ge=7, le=180)
    customer_segment: Optional[str] = "Surge Event"


class DemandSurgeSimulationResponse(BaseModel):
    product_sku: str
    product_name: str
    surge_percentage: float
    duration_days: int
    baseline_daily_demand: float
    surged_daily_demand: float
    total_additional_demand_units: int
    
    current_available_stock: int
    original_runout_days: float
    accelerated_runout_days: float
    projected_stockout_date: date
    deficit_units_at_horizon: int
    
    primary_supplier_code: str
    primary_supplier_lead_time_days: int
    supplier_capacity_headroom: int
    capacity_deficit: bool
    recommended_procurement_action: str
