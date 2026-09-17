from typing import List, Optional
from sqlalchemy import String, Float, Integer, Boolean, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class ProductCategory(Base, TimestampMixin):
    __tablename__ = "product_categories"

    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    products: Mapped[List["Product"]] = relationship("Product", back_populates="category")


class Product(Base, TimestampMixin):
    __tablename__ = "products"

    sku: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    category_id: Mapped[str] = mapped_column(String(36), ForeignKey("product_categories.id"), index=True, nullable=False)
    unit_of_measure: Mapped[str] = mapped_column(String(20), default="EA", nullable=False)
    
    # Cost & Criticality
    standard_cost: Mapped[float] = mapped_column(Float, nullable=False)
    target_inventory: Mapped[int] = mapped_column(Integer, default=1000, nullable=False)
    safety_stock_units: Mapped[int] = mapped_column(Integer, default=200, nullable=False)
    reorder_point_units: Mapped[int] = mapped_column(Integer, default=400, nullable=False)
    is_critical: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    shelf_life_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    category: Mapped["ProductCategory"] = relationship("ProductCategory", back_populates="products")
    supplier_prices: Mapped[List["SupplierPrice"]] = relationship("SupplierPrice", back_populates="product", cascade="all, delete-orphan")
    inventory_records: Mapped[List["Inventory"]] = relationship("Inventory", back_populates="product", cascade="all, delete-orphan")
    demand_history: Mapped[List["DemandHistory"]] = relationship("DemandHistory", back_populates="product", cascade="all, delete-orphan")
    demand_forecasts: Mapped[List["DemandForecast"]] = relationship("DemandForecast", back_populates="product", cascade="all, delete-orphan")
    order_items: Mapped[List["PurchaseOrderItem"]] = relationship("PurchaseOrderItem", back_populates="product")
