"""Supplier, SupplierProduct, and Contract SQLAlchemy models."""

from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy import String, Float, Integer, ForeignKey, DateTime, JSON, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin


class Supplier(Base, UUIDMixin, TimestampMixin):
    """Supplier profile with operational reliability and provenance."""
    __tablename__ = "suppliers"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    capacity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    reliability_score: Mapped[float] = mapped_column(Float, default=0.95, nullable=False)
    # Provenance: 'real_pilot' | 'real_directory' | 'synthetic'
    data_provenance: Mapped[str] = mapped_column(String(50), default="synthetic", nullable=False)

    # Relationships
    supplier_products: Mapped[List["SupplierProduct"]] = relationship(
        "SupplierProduct", back_populates="supplier", cascade="all, delete-orphan"
    )
    contracts: Mapped[List["Contract"]] = relationship(
        "Contract", back_populates="supplier", cascade="all, delete-orphan"
    )
    purchase_orders: Mapped[List["PurchaseOrder"]] = relationship(
        "PurchaseOrder", back_populates="supplier"
    )


class SupplierProduct(Base, UUIDMixin, TimestampMixin):
    """Catalog entry linking supplier and product with pricing and lead times."""
    __tablename__ = "supplier_products"

    supplier_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False)
    capacity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    min_order_qty: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    data_provenance: Mapped[str] = mapped_column(String(50), default="synthetic", nullable=False)

    # Relationships
    supplier: Mapped["Supplier"] = relationship("Supplier", back_populates="supplier_products")
    product: Mapped["Product"] = relationship("Product", back_populates="supplier_products")


class Contract(Base, UUIDMixin, TimestampMixin):
    """Supplier master contract terms, order limits, and exclusivity clauses."""
    __tablename__ = "contracts"

    supplier_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True)
    min_order_qty: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    max_order_qty: Mapped[float] = mapped_column(Float, default=100000.0, nullable=False)
    exclusivity_terms: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    valid_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    data_provenance: Mapped[str] = mapped_column(String(50), default="synthetic", nullable=False)

    # Relationships
    supplier: Mapped["Supplier"] = relationship("Supplier", back_populates="contracts")
