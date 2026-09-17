from enum import Enum
from sqlalchemy import String, Float, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin


class LocationType(str, Enum):
    SUPPLIER_FACILITY = "SUPPLIER_FACILITY"
    CENTRAL_WAREHOUSE = "CENTRAL_WAREHOUSE"
    REGIONAL_HUB = "REGIONAL_HUB"
    MANUFACTURING_PLANT = "MANUFACTURING_PLANT"
    PORT_OF_ENTRY = "PORT_OF_ENTRY"


class Location(Base, TimestampMixin):
    __tablename__ = "locations"

    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[LocationType] = mapped_column(SQLEnum(LocationType), default=LocationType.CENTRAL_WAREHOUSE)
    address: Mapped[str] = mapped_column(String(255), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state_province: Mapped[str] = mapped_column(String(100), nullable=True)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)  # APAC, NA, EMEA, LATAM
    latitude: Mapped[float] = mapped_column(Float, nullable=True)
    longitude: Mapped[float] = mapped_column(Float, nullable=True)
