from typing import List, Optional
from pydantic import BaseModel
from app.models.supplier import SupplierTier


class ProductSupplierAllocationSchema(BaseModel):
    supplier_id: str
    supplier_code: str
    supplier_name: str
    tier: SupplierTier
    unit_price: float
    currency: str
    lead_time_days: int
    overall_risk_score: float
    available_capacity: int
    is_primary: bool
    current_allocation_pct: float


class ProductDetailSchema(BaseModel):
    id: str
    sku: str
    name: str
    category_id: str
    category_code: str
    category_name: str
    standard_cost: float
    target_inventory: int
    safety_stock_units: int
    reorder_point_units: int
    is_critical: bool
    unit_of_measure: str
    
    # Inventory Snapshot
    total_on_hand: int
    total_available: int
    days_of_supply: float
    stock_status: str  # 'HEALTHY', 'LOW_STOCK', 'CRITICAL_SHORTAGE', 'EXCESS'
    
    # Sourcing & Concentration
    qualified_suppliers_count: int
    primary_supplier_code: Optional[str] = None
    primary_supplier_name: Optional[str] = None
    single_source_risk: bool
    suppliers: List[ProductSupplierAllocationSchema]
