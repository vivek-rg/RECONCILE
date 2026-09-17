from datetime import date, datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, AliasChoices


class CurrencyCode(str, Enum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"
    CNY = "CNY"
    INR = "INR"


class RawSupplierIngestSchema(BaseModel):
    code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=255)
    country: str = Field(..., min_length=2, max_length=100)
    region: str = Field(..., min_length=2, max_length=100)
    currency: CurrencyCode = CurrencyCode.USD
    tier: Optional[str] = "STANDARD"
    contact_email: Optional[str] = None
    average_lead_time_days: Optional[int] = 14
    max_monthly_capacity_units: Optional[int] = 50000
    risk_score: Optional[float] = Field(20.0, ge=0.0, le=100.0)


class RawProductIngestSchema(BaseModel):
    sku: str = Field(..., min_length=2, max_length=100)
    name: str = Field(..., min_length=2, max_length=255)
    category_code: str = Field(..., min_length=2, max_length=50)
    standard_cost: float = Field(..., gt=0.0)
    target_inventory: int = Field(1000, ge=0)
    safety_stock_units: int = Field(200, ge=0)
    reorder_point_units: int = Field(400, ge=0)
    is_critical: bool = False
    unit_of_measure: str = "EA"


class RawPriceIngestSchema(BaseModel):
    supplier_code: str
    product_sku: str
    unit_price: float = Field(..., gt=0.0)
    currency: CurrencyCode = CurrencyCode.USD
    lead_time_days: int = Field(14, gt=0)
    min_quantity: int = Field(1, ge=1)
    effective_from: Optional[date] = None


class RawInventoryIngestSchema(BaseModel):
    product_sku: str
    location_code: str
    quantity_on_hand: int = Field(..., ge=0)
    quantity_reserved: int = Field(0, ge=0)
    quantity_on_order: int = Field(0, ge=0)
    reorder_point: Optional[int] = None
    safety_stock: Optional[int] = None


class RawEventIngestSchema(BaseModel):
    source: str = Field(..., min_length=2)
    signal_type: str = Field(validation_alias=AliasChoices("signal_type", "event_type"))
    headline: str = Field(..., min_length=5)
    payload: Dict[str, Any] = Field(default_factory=dict)
    confidence: float = Field(0.9, ge=0.0, le=1.0)
    country: Optional[str] = None
    timestamp: Optional[datetime] = None


class IngestionResponseSchema(BaseModel):
    status: str
    records_received: int
    records_valid: int
    records_cleansed: int
    records_rejected: int
    errors: List[str] = Field(default_factory=list)
    connector: str
