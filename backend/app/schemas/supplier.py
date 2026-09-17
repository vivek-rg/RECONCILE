from typing import List, Optional, Dict, Any
from datetime import date, datetime
from pydantic import BaseModel, Field
from app.models.supplier import SupplierTier, SupplierStatus


class SupplierSummarySchema(BaseModel):
    id: str
    code: str
    name: str
    tier: SupplierTier
    status: SupplierStatus
    country: str
    region: str
    currency: str
    overall_risk_score: float
    operational_reliability: float
    quality_score: float
    average_lead_time_days: int
    available_monthly_capacity_units: int
    products_supplied_count: int


class SuppliedProductItemSchema(BaseModel):
    product_id: str
    sku: str
    name: str
    category_name: str
    unit_price: float
    currency: str
    lead_time_days: int
    min_quantity: int
    is_critical: bool
    current_allocation_pct: float
    annual_spend_usd: float


class AlternativeSupplierCandidateSchema(BaseModel):
    supplier_id: str
    supplier_code: str
    supplier_name: str
    country: str
    tier: SupplierTier
    unit_price: float
    price_delta_pct: float  # vs primary supplier (+5%, -10%, etc.)
    lead_time_days: int
    overall_risk_score: float
    risk_delta: float
    available_capacity: int
    operational_reliability: float
    suitability_score: float  # 0 to 100 weighted fit score


class ProductAlternativesMapSchema(BaseModel):
    product_sku: str
    product_name: str
    primary_price: float
    alternatives: List[AlternativeSupplierCandidateSchema]


class PerformanceTrendItemSchema(BaseModel):
    period: str  # e.g. "2026-Q1" or "2026-03"
    on_time_in_full_rate: float
    defect_rate_ppm: float
    average_delay_days: float
    total_orders: int


class SupplierDigitalProfileSchema(BaseModel):
    # Base Identity
    id: str
    code: str
    name: str
    tier: SupplierTier
    status: SupplierStatus
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    country: str
    region: str
    currency: str
    payment_terms: str

    # 360-Degree Scores & Metrics
    overall_risk_score: float
    financial_health_score: float
    geopolitical_risk_score: float
    operational_reliability: float
    quality_score: float
    esg_score: float
    enterprise_spend_share_pct: float

    # Operational Parameters
    average_lead_time_days: int
    expedited_lead_time_days: int
    max_monthly_capacity_units: int
    available_monthly_capacity_units: int
    capacity_utilization_pct: float
    min_order_quantity: int
    is_single_source_capable: bool
    iso_certified: bool
    summary_notes: str

    # Supplied SKUs & Spend
    supplied_products: List[SuppliedProductItemSchema]
    total_annual_spend_usd: float
    open_purchase_orders_count: int
    open_purchase_orders_value_usd: float

    # Performance History
    performance_trends: List[PerformanceTrendItemSchema]

    # Alternative Discovery Matrix for Supplied SKUs
    alternatives_by_product: List[ProductAlternativesMapSchema]
