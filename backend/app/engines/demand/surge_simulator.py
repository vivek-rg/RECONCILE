import math
from datetime import date, timedelta
from typing import Dict, Any, Optional
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (
    Product,
    SupplierPrice,
    Supplier,
    SupplierProfile,
    Inventory,
    DemandHistory,
)
from app.engines.demand.forecasting import default_forecaster
from app.schemas.demand import (
    DemandSurgeSimulationRequest,
    DemandSurgeSimulationResponse,
)


class DemandSurgeSimulator:
    """
    Simulation Engine for Demonstration Scenario 3 (Demand Surge).
    Simulates sudden macroeconomic or customer demand spikes on product inventory and supplier capacity.
    """

    async def simulate_surge(
        self, session: AsyncSession, request: DemandSurgeSimulationRequest
    ) -> DemandSurgeSimulationResponse:
        """Simulate demand surge impact on inventory runway and supplier capacity."""
        stmt = (
            select(Product)
            .where(Product.sku == request.product_sku.upper())
            .options(
                selectinload(Product.inventory_records),
                selectinload(Product.demand_history),
                selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier).selectinload(Supplier.profile),
            )
        )
        result = await session.execute(stmt)
        product = result.scalar_one_or_none()
        if not product:
            raise ValueError(f"Product '{request.product_sku}' not found.")

        # 1. Historical Baseline Demand
        history = [(dh.date, dh.quantity_demanded) for dh in product.demand_history]
        stats = default_forecaster.calculate_demand_stats(product.sku, product.name, history)
        base_daily = max(1.0, stats.daily_average_demand)

        # 2. Surged Demand Rate
        surge_mult = 1.0 + (request.surge_percentage / 100.0)
        surged_daily = round(base_daily * surge_mult, 1)
        total_addl_demand = int(math.ceil((surged_daily - base_daily) * request.duration_days))

        # 3. Available Inventory & Run-out comparison
        avail_stock = sum(inv.available_quantity for inv in product.inventory_records)
        orig_runout = round(avail_stock / base_daily, 1)
        surged_runout = round(avail_stock / surged_daily, 1)

        today = date.today()
        stockout_date = today + timedelta(days=int(surged_runout))
        
        # Deficit at horizon
        total_demand_during_horizon = int(surged_daily * request.duration_days)
        deficit_units = max(0, total_demand_during_horizon - avail_stock)

        # 4. Supplier Capacity Check
        primary_sp = product.supplier_prices[0] if product.supplier_prices else None
        primary_sup = primary_sp.supplier if primary_sp else None
        primary_prof = primary_sup.profile if primary_sup else None

        avail_monthly_cap = primary_prof.available_monthly_capacity_units if primary_prof else 10000
        lt_days = primary_sp.lead_time_days if primary_sp else 14

        monthly_surged_requirement = int(surged_daily * 30)
        capacity_deficit = monthly_surged_requirement > avail_monthly_cap

        # Recommendation narrative
        if capacity_deficit:
            action = (
                f"ACTIVATE MULTI-SOURCING IMMEDIATELY. Primary vendor {primary_sup.code} available capacity "
                f"({avail_monthly_cap:,} units/mo) is insufficient to satisfy surged requirement ({monthly_surged_requirement:,} units/mo). "
                f"Split allocation with qualified secondary suppliers to avert stockout."
            )
        elif surged_runout < lt_days:
            action = (
                f"EXPEDITE IMMEDIATE EMERGENCY REORDER. Inventory runway ({surged_runout:.1f} days) is less than "
                f"supplier lead time ({lt_days} days). Stockout of {deficit_units:,} units will occur on {stockout_date.isoformat()}."
            )
        else:
            action = (
                f"INCREASE REGULAR PURCHASE ORDER ALLOCATION. Available capacity headroom ({avail_monthly_cap:,} units) "
                f"can accommodate the +{request.surge_percentage}% surge. Issue replenishment PO of {deficit_units:,} units."
            )

        return DemandSurgeSimulationResponse(
            product_sku=product.sku,
            product_name=product.name,
            surge_percentage=request.surge_percentage,
            duration_days=request.duration_days,
            baseline_daily_demand=base_daily,
            surged_daily_demand=surged_daily,
            total_additional_demand_units=total_addl_demand,
            current_available_stock=avail_stock,
            original_runout_days=orig_runout,
            accelerated_runout_days=surged_runout,
            projected_stockout_date=stockout_date,
            deficit_units_at_horizon=deficit_units,
            primary_supplier_code=primary_sup.code if primary_sup else "N/A",
            primary_supplier_lead_time_days=lt_days,
            supplier_capacity_headroom=avail_monthly_cap,
            capacity_deficit=capacity_deficit,
            recommended_procurement_action=action,
        )


demand_surge_simulator = DemandSurgeSimulator()
