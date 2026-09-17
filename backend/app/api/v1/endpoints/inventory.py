from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.demand import (
    InventoryHealthSummarySchema,
    ShortageAlertSchema,
)
from app.engines.demand import inventory_engine

router = APIRouter()


@router.get("/inventory/health", response_model=InventoryHealthSummarySchema, tags=["Demand & Inventory Intelligence"])
async def get_inventory_health(db: AsyncSession = Depends(get_db)):
    """Get enterprise inventory health scorecard: days of supply, safety stock health, excess, and shortage status."""
    return await inventory_engine.get_inventory_health_summary(db)


@router.get("/inventory/shortages", response_model=List[ShortageAlertSchema], tags=["Demand & Inventory Intelligence"])
async def get_shortage_alerts(db: AsyncSession = Depends(get_db)):
    """Get active stockout alerts where days of supply is less than or near supplier replenishment lead time."""
    return await inventory_engine.get_shortage_alerts(db)
