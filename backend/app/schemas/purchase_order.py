"""Pydantic schemas for Purchase Orders and line items."""

from typing import List
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class PurchaseOrderItemBase(BaseModel):
    product_id: str
    quantity: float = Field(..., gt=0)
    price: float = Field(..., gt=0)


class PurchaseOrderItemCreate(PurchaseOrderItemBase):
    pass


class PurchaseOrderItemResponse(PurchaseOrderItemBase):
    id: str
    po_id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class PurchaseOrderBase(BaseModel):
    supplier_id: str
    date: datetime
    status: str = "placed"
    total_value: float = Field(default=0.0, ge=0)
    data_provenance: str = "synthetic"


class PurchaseOrderCreate(PurchaseOrderBase):
    items: List[PurchaseOrderItemCreate] = []


class PurchaseOrderResponse(PurchaseOrderBase):
    id: str
    items: List[PurchaseOrderItemResponse] = []
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
