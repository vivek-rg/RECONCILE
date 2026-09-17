from enum import Enum
from typing import List, Optional
from datetime import date
from sqlalchemy import String, Float, Integer, Boolean, Date, Enum as SQLEnum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class SupplierTier(str, Enum):
    STRATEGIC = "STRATEGIC"
    PREFERRED = "PREFERRED"
    STANDARD = "STANDARD"
    BACKUP = "BACKUP"
    PROBATIONARY = "PROBATIONARY"


class SupplierStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RESTRICTED = "RESTRICTED"
    DISRUPTED = "DISRUPTED"
    INACTIVE = "INACTIVE"


class Supplier(Base, TimestampMixin):
    __tablename__ = "suppliers"

    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    tier: Mapped[SupplierTier] = mapped_column(SQLEnum(SupplierTier), default=SupplierTier.STANDARD, nullable=False)
    status: Mapped[SupplierStatus] = mapped_column(SQLEnum(SupplierStatus), default=SupplierStatus.ACTIVE, nullable=False)
    contact_email: Mapped[str] = mapped_column(String(255), nullable=True)
    contact_phone: Mapped[str] = mapped_column(String(50), nullable=True)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    payment_terms: Mapped[str] = mapped_column(String(50), default="Net 30")
    primary_location_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("locations.id"), nullable=True)

    # Relationships
    profile: Mapped[Optional["SupplierProfile"]] = relationship("SupplierProfile", back_populates="supplier", uselist=False, cascade="all, delete-orphan")
    prices: Mapped[List["SupplierPrice"]] = relationship("SupplierPrice", back_populates="supplier", cascade="all, delete-orphan")
    capacities: Mapped[List["SupplierCapacity"]] = relationship("SupplierCapacity", back_populates="supplier", cascade="all, delete-orphan")
    performances: Mapped[List["SupplierPerformance"]] = relationship("SupplierPerformance", back_populates="supplier", cascade="all, delete-orphan")
    contracts: Mapped[List["Contract"]] = relationship("Contract", back_populates="supplier")
    purchase_orders: Mapped[List["PurchaseOrder"]] = relationship("PurchaseOrder", back_populates="supplier")


class SupplierProfile(Base, TimestampMixin):
    """Digital Twin / 360-degree profile of the supplier."""
    __tablename__ = "supplier_profiles"

    supplier_id: Mapped[str] = mapped_column(String(36), ForeignKey("suppliers.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Aggregated Operational & Risk Metrics (0.0 to 100.0)
    overall_risk_score: Mapped[float] = mapped_column(Float, default=20.0, nullable=False)  # Lower is safer
    financial_health_score: Mapped[float] = mapped_column(Float, default=80.0, nullable=False)  # Higher is healthier
    geopolitical_risk_score: Mapped[float] = mapped_column(Float, default=15.0, nullable=False)
    operational_reliability: Mapped[float] = mapped_column(Float, default=90.0, nullable=False) # % on-time in-full
    quality_score: Mapped[float] = mapped_column(Float, default=95.0, nullable=False)            # 100 - defect %
    esg_score: Mapped[float] = mapped_column(Float, default=75.0, nullable=False)
    concentration_share: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)      # % of spend or category allocation

    # Capabilities & Characteristics
    average_lead_time_days: Mapped[int] = mapped_column(Integer, default=14, nullable=False)
    expedited_lead_time_days: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    max_monthly_capacity_units: Mapped[int] = mapped_column(Integer, default=50000, nullable=False)
    available_monthly_capacity_units: Mapped[int] = mapped_column(Integer, default=20000, nullable=False)
    min_order_quantity: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    
    # Strategic Attributes
    is_single_source_capable: Mapped[bool] = mapped_column(Boolean, default=False)
    iso_certified: Mapped[bool] = mapped_column(Boolean, default=True)
    summary_notes: Mapped[str] = mapped_column(Text, default="")

    # Relationship
    supplier: Mapped["Supplier"] = relationship("Supplier", back_populates="profile")


class SupplierPrice(Base, TimestampMixin):
    """Supplier catalog pricing per SKU with tiered brackets."""
    __tablename__ = "supplier_prices"

    supplier_id: Mapped[str] = mapped_column(String(36), ForeignKey("suppliers.id", ondelete="CASCADE"), index=True, nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id", ondelete="CASCADE"), index=True, nullable=False)
    
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    min_quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=14, nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    price_change_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    supplier: Mapped["Supplier"] = relationship("Supplier", back_populates="prices")
    product: Mapped["Product"] = relationship("Product", back_populates="supplier_prices")


class SupplierCapacity(Base, TimestampMixin):
    """Periodic capacity allotment per supplier and product line."""
    __tablename__ = "supplier_capacities"

    supplier_id: Mapped[str] = mapped_column(String(36), ForeignKey("suppliers.id", ondelete="CASCADE"), index=True, nullable=False)
    product_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    period_year: Mapped[int] = mapped_column(Integer, nullable=False)
    period_month: Mapped[int] = mapped_column(Integer, nullable=False)
    total_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    committed_capacity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    available_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    utilization_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    supplier: Mapped["Supplier"] = relationship("Supplier", back_populates="capacities")


class SupplierPerformance(Base, TimestampMixin):
    """Monthly historical performance ledger."""
    __tablename__ = "supplier_performances"

    supplier_id: Mapped[str] = mapped_column(String(36), ForeignKey("suppliers.id", ondelete="CASCADE"), index=True, nullable=False)
    period_year: Mapped[int] = mapped_column(Integer, nullable=False)
    period_month: Mapped[int] = mapped_column(Integer, nullable=False)
    
    total_orders: Mapped[int] = mapped_column(Integer, default=0)
    on_time_orders: Mapped[int] = mapped_column(Integer, default=0)
    on_time_in_full_rate: Mapped[float] = mapped_column(Float, default=100.0) # OTIF %
    defect_rate_ppm: Mapped[float] = mapped_column(Float, default=0.0)        # Parts Per Million
    average_delay_days: Mapped[float] = mapped_column(Float, default=0.0)
    cost_variance_rate: Mapped[float] = mapped_column(Float, default=0.0)    # % variance against quote

    supplier: Mapped["Supplier"] = relationship("Supplier", back_populates="performances")
