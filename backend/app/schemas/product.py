"""Pydantic schemas for Products and Inventory."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class ProductBase(BaseModel):
    name: str
    category: str
    unit_of_measure: str = "units"


class ProductCreate(ProductBase):
    pass


class ProductResponse(ProductBase):
    id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class InventoryBase(BaseModel):
    product_id: str
    warehouse_id: str = "WH-MAIN"
    quantity: float = Field(default=0.0, ge=0)
    safety_stock: float = Field(default=0.0, ge=0)
    data_provenance: str = "synthetic"


class InventoryCreate(InventoryBase):
    pass


class InventoryResponse(InventoryBase):
    id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
