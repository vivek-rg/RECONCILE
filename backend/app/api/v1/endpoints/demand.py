from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models import Product, DemandHistory
from app.schemas.demand import (
    DemandHistoryPointSchema,
    ProductForecastResponseSchema,
    DemandSurgeSimulationRequest,
    DemandSurgeSimulationResponse,
)
from app.engines.demand import default_forecaster, demand_surge_simulator

router = APIRouter()


@router.get("/demand/history/{identifier}", response_model=List[DemandHistoryPointSchema], tags=["Demand & Inventory Intelligence"])
async def get_demand_history(
    identifier: str,
    days: int = Query(90, ge=7, le=365, description="Number of historical days"),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve historical daily consumption data points for a product SKU or ID."""
    stmt = (
        select(Product)
        .where((Product.id == identifier) | (Product.sku == identifier.upper()))
        .options(selectinload(Product.demand_history))
    )
    result = await db.execute(stmt)
    prod = result.scalar_one_or_none()
    if not prod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Product '{identifier}' not found.")

    sorted_history = sorted(prod.demand_history, key=lambda x: x.date, reverse=True)[:days]
    return [
        DemandHistoryPointSchema(
            date=dh.date,
            quantity_demanded=dh.quantity_demanded,
            quantity_fulfilled=dh.quantity_fulfilled,
            lost_sales_quantity=dh.lost_sales_quantity,
        )
        for dh in reversed(sorted_history)
    ]


@router.get("/demand/forecast/{identifier}", response_model=ProductForecastResponseSchema, tags=["Demand & Inventory Intelligence"])
async def get_demand_forecast(
    identifier: str,
    horizon_days: int = Query(30, ge=7, le=180, description="Forecast horizon days"),
    surge_multiplier: float = Query(1.0, ge=0.5, le=5.0, description="Demand multiplier adjustment"),
    db: AsyncSession = Depends(get_db),
):
    """Generate statistical exponential smoothing forecast with 95% confidence intervals."""
    stmt = (
        select(Product)
        .where((Product.id == identifier) | (Product.sku == identifier.upper()))
        .options(selectinload(Product.demand_history))
    )
    result = await db.execute(stmt)
    prod = result.scalar_one_or_none()
    if not prod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Product '{identifier}' not found.")

    history = [(dh.date, dh.quantity_demanded) for dh in prod.demand_history]
    stats = default_forecaster.calculate_demand_stats(prod.sku, prod.name, history)
    forecast_points = default_forecaster.fit_predict(
        history, horizon_days=horizon_days, surge_multiplier=surge_multiplier
    )
    total_proj = sum(p.forecasted_quantity for p in forecast_points)

    return ProductForecastResponseSchema(
        product_sku=prod.sku,
        product_name=prod.name,
        model_version=default_forecaster.model_version,
        forecast_horizon_days=horizon_days,
        baseline_stats=stats,
        forecast_points=forecast_points,
        total_projected_demand=round(total_proj, 1),
    )


@router.post("/demand/surge-simulation", response_model=DemandSurgeSimulationResponse, tags=["Demand & Inventory Intelligence"])
async def simulate_demand_surge(
    request: DemandSurgeSimulationRequest,
    db: AsyncSession = Depends(get_db),
):
    """Simulate macroeconomic demand surge scenario (+X% over N days) and compute runway deficit."""
    try:
        return await demand_surge_simulator.simulate_surge(db, request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
