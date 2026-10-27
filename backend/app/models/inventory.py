"""Inventory and safety stock SQLAlchemy models."""

from typing import TYPE_CHECKING
from sqlalchemy import String, Float, ForeignKey, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.product import Product


class Inventory(Base, UUIDMixin, TimestampMixin):
    """Warehouse inventory tracking with safety stock threshold."""
    __tablename__ = "inventory"

    product_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    warehouse_id: Mapped[str] = mapped_column(String(100), default="WH-MAIN", nullable=False, index=True)
    quantity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    safety_stock: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    data_provenance: Mapped[str] = mapped_column(String(50), default="synthetic", nullable=False)

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="inventory_records")
