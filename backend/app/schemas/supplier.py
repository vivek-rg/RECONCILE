"""Pydantic schemas for Suppliers, Products, and Contracts."""

from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class SupplierProductBase(BaseModel):
    product_id: str
    price: float = Field(..., gt=0)
    lead_time_days: int = Field(..., ge=1)
    capacity: float = Field(..., ge=0)
    min_order_qty: float = Field(default=1.0, ge=0)
    data_provenance: str = "synthetic"


class SupplierProductCreate(SupplierProductBase):
    pass


class SupplierProductResponse(SupplierProductBase):
    id: str
    supplier_id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ContractBase(BaseModel):
    min_order_qty: float = 0.0
    max_order_qty: float = 100000.0
    exclusivity_terms: Optional[str] = None
    valid_until: Optional[datetime] = None
    data_provenance: str = "synthetic"


class ContractResponse(ContractBase):
    id: str
    supplier_id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class SupplierBase(BaseModel):
    name: str
    category: str
    location: str
    lat: float
    lng: float
    capacity: float = Field(default=0.0, ge=0)
    status: str = "active"
    reliability_score: float = Field(default=0.95, ge=0, le=1.0)
    data_provenance: str = "synthetic"


class SupplierCreate(SupplierBase):
    pass


class SupplierResponse(SupplierBase):
    id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class SupplierDetailResponse(SupplierResponse):
    supplier_products: List[SupplierProductResponse] = []
    contracts: List[ContractResponse] = []
    model_config = ConfigDict(from_attributes=True)
