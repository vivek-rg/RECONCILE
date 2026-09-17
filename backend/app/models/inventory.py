from datetime import date
from typing import Optional
from sqlalchemy import String, Float, Integer, Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class Inventory(Base, TimestampMixin):
    __tablename__ = "inventory"

    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id", ondelete="CASCADE"), index=True, nullable=False)
    location_id: Mapped[str] = mapped_column(String(36), ForeignKey("locations.id"), index=True, nullable=False)
    
    quantity_on_hand: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quantity_reserved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quantity_on_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    available_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    reorder_point: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    safety_stock: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    max_stock_level: Mapped[int] = mapped_column(Integer, default=2000, nullable=False)
    days_of_supply: Mapped[float] = mapped_column(Float, default=30.0, nullable=False)
    inventory_holding_cost_annual_pct: Mapped[float] = mapped_column(Float, default=18.0)

    __table_args__ = (UniqueConstraint("product_id", "location_id", name="uq_product_location_inv"),)

    product: Mapped["Product"] = relationship("Product", back_populates="inventory_records")


class DemandHistory(Base, TimestampMixin):
    __tablename__ = "demand_history"

    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id", ondelete="CASCADE"), index=True, nullable=False)
    date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    quantity_demanded: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_fulfilled: Mapped[int] = mapped_column(Integer, nullable=False)
    lost_sales_quantity: Mapped[int] = mapped_column(Integer, default=0)
    customer_segment: Mapped[str] = mapped_column(String(100), default="Standard")

    __table_args__ = (UniqueConstraint("product_id", "date", name="uq_product_demand_date"),)

    product: Mapped["Product"] = relationship("Product", back_populates="demand_history")


class DemandForecast(Base, TimestampMixin):
    __tablename__ = "demand_forecasts"

    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id", ondelete="CASCADE"), index=True, nullable=False)
    forecast_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    forecasted_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_lower_bound: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_upper_bound: Mapped[float] = mapped_column(Float, nullable=False)
    
    model_version: Mapped[str] = mapped_column(String(100), default="baseline-exponential-smoothing")
    surge_multiplier: Mapped[float] = mapped_column(Float, default=1.0)  # Used for demand surge simulation

    __table_args__ = (UniqueConstraint("product_id", "forecast_date", "model_version", name="uq_product_forecast_period"),)

    product: Mapped["Product"] = relationship("Product", back_populates="demand_forecasts")
