"""Product catalog SQLAlchemy model."""

from typing import List
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin


class Product(Base, UUIDMixin, TimestampMixin):
    """Normalized master SKU."""
    __tablename__ = "products"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    unit_of_measure: Mapped[str] = mapped_column(String(50), default="units", nullable=False)

    # Relationships
    supplier_products: Mapped[List["SupplierProduct"]] = relationship(
        "SupplierProduct", back_populates="product", cascade="all, delete-orphan"
    )
    order_items: Mapped[List["PurchaseOrderItem"]] = relationship(
        "PurchaseOrderItem", back_populates="product"
    )
    inventory_records: Mapped[List["Inventory"]] = relationship(
        "Inventory", back_populates="product", cascade="all, delete-orphan"
    )
