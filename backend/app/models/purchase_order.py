"""PurchaseOrder and PurchaseOrderItem SQLAlchemy models."""

from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy import String, Float, Integer, ForeignKey, DateTime, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin


class PurchaseOrder(Base, UUIDMixin, TimestampMixin):
    """Purchase Order placed with a supplier."""
    __tablename__ = "purchase_orders"

    supplier_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    # Status: 'draft' | 'placed' | 'confirmed' | 'in_transit' | 'delivered' | 'cancelled' | 'delayed'
    status: Mapped[str] = mapped_column(String(50), default="placed", nullable=False)
    total_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    data_provenance: Mapped[str] = mapped_column(String(50), default="synthetic", nullable=False)

    # Relationships
    supplier: Mapped["Supplier"] = relationship("Supplier", back_populates="purchase_orders")
    items: Mapped[List["PurchaseOrderItem"]] = relationship(
        "PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan"
    )
    affected_records: Mapped[List["AffectedOrder"]] = relationship(
        "AffectedOrder", back_populates="purchase_order", cascade="all, delete-orphan"
    )


class PurchaseOrderItem(Base, UUIDMixin, TimestampMixin):
    """Line item within a Purchase Order."""
    __tablename__ = "purchase_order_items"

    po_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)

    # Relationships
    purchase_order: Mapped["PurchaseOrder"] = relationship("PurchaseOrder", back_populates="items")
    product: Mapped["Product"] = relationship("Product", back_populates="order_items")
