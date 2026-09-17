import math
from datetime import date, timedelta
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (
    Product,
    ProductCategory,
    Inventory,
    DemandHistory,
    SupplierPrice,
    Supplier,
)
from app.engines.demand.forecasting import default_forecaster
from app.schemas.demand import (
    InventoryHealthItemSchema,
    InventoryHealthSummarySchema,
    ShortageAlertSchema,
)


class InventoryEngine:
    """
    Statistical Safety Stock, Dynamic Reorder Point, and Shortage Detection Engine.
    """

    @staticmethod
    def calculate_statistical_safety_stock(
        mean_daily_demand: float,
        std_daily_demand: float,
        lead_time_days: int,
        lead_time_std_dev: float = 1.5,
        service_level_z: float = 1.645,  # 95% service level
    ) -> int:
        """
        Calculates standard statistical safety stock:
        SS = Z * sqrt( (L * sigma_D^2) + (D^2 * sigma_L^2) )
        """
        variance = (lead_time_days * (std_daily_demand ** 2)) + ((mean_daily_demand ** 2) * (lead_time_std_dev ** 2))
        ss = service_level_z * math.sqrt(max(1.0, variance))
        return max(10, int(math.ceil(ss)))

    @staticmethod
    def calculate_reorder_point(
        mean_daily_demand: float,
        lead_time_days: int,
        safety_stock: int,
    ) -> int:
        """ROP = (Demand during Lead Time) + Safety Stock."""
        ddlt = mean_daily_demand * lead_time_days
        return int(math.ceil(ddlt + safety_stock))

    async def get_inventory_health_summary(self, session: AsyncSession) -> InventoryHealthSummarySchema:
        """Evaluate inventory health, safety buffer health, and stockout timeline across all products."""
        prod_stmt = select(Product).options(
            selectinload(Product.category),
            selectinload(Product.inventory_records),
            selectinload(Product.demand_history),
            selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier),
        )
        products = (await session.execute(prod_stmt)).scalars().all()

        items: List[InventoryHealthItemSchema] = []
        today = date.today()

        total_value = 0.0
        healthy_count = 0
        low_count = 0
        crit_count = 0
        excess_count = 0
        total_dos = 0.0

        for prod in products:
            # Aggregate stock
            on_hand = sum(inv.quantity_on_hand for inv in prod.inventory_records)
            reserved = sum(inv.quantity_reserved for inv in prod.inventory_records)
            on_order = sum(inv.quantity_on_order for inv in prod.inventory_records)
            available = max(0, on_hand - reserved)
            
            total_value += on_hand * prod.standard_cost

            # Extract demand history
            history = [(dh.date, dh.quantity_demanded) for dh in prod.demand_history]
            stats = default_forecaster.calculate_demand_stats(prod.sku, prod.name, history)
            daily_rate = max(1.0, stats.daily_average_demand)
            std_rate = max(0.5, stats.daily_demand_std_dev)

            # Get primary supplier lead time
            lead_time = 14
            if prod.supplier_prices:
                lead_time = min(sp.lead_time_days for sp in prod.supplier_prices)

            calc_ss = self.calculate_statistical_safety_stock(daily_rate, std_rate, lead_time)
            calc_rop = self.calculate_reorder_point(daily_rate, lead_time, calc_ss)

            # Days of supply and runout horizon
            dos = round(available / daily_rate, 1)
            total_dos += dos
            runout_days = dos
            stockout_date = today + timedelta(days=int(runout_days))

            # Stock status determination
            if dos < (lead_time * 0.5):
                status = "CRITICAL_SHORTAGE"
                crit_count += 1
            elif dos < lead_time:
                status = "LOW_STOCK"
                low_count += 1
            elif dos > 55.0:
                status = "EXCESS"
                excess_count += 1
            else:
                status = "HEALTHY"
                healthy_count += 1

            items.append(
                InventoryHealthItemSchema(
                    product_sku=prod.sku,
                    product_name=prod.name,
                    category_name=prod.category.name if prod.category else "General",
                    is_critical=prod.is_critical,
                    quantity_on_hand=on_hand,
                    quantity_reserved=reserved,
                    available_quantity=available,
                    quantity_on_order=on_order,
                    daily_demand_rate=daily_rate,
                    days_of_supply=dos,
                    calculated_safety_stock=calc_ss,
                    calculated_reorder_point=calc_rop,
                    current_safety_stock=prod.safety_stock_units,
                    current_reorder_point=prod.reorder_point_units,
                    stock_status=status,
                    projected_runout_days=runout_days,
                    projected_stockout_date=stockout_date,
                )
            )

        avg_dos = round(total_dos / max(1, len(products)), 1)

        return InventoryHealthSummarySchema(
            total_skus=len(products),
            healthy_skus_count=healthy_count,
            low_stock_skus_count=low_count,
            critical_shortage_skus_count=crit_count,
            excess_stock_skus_count=excess_count,
            average_days_of_supply=avg_dos,
            total_inventory_value_usd=round(total_value, 2),
            items=items,
        )

    async def get_shortage_alerts(self, session: AsyncSession) -> List[ShortageAlertSchema]:
        """Detect impending shortages where available stock cannot cover supplier replenishment lead time."""
        summary = await self.get_inventory_health_summary(session)
        alerts: List[ShortageAlertSchema] = []
        today = date.today()

        for item in summary.items:
            # Query product suppliers
            prod_res = await session.execute(
                select(Product)
                .where(Product.sku == item.product_sku)
                .options(selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier))
            )
            prod = prod_res.scalar_one_or_none()
            if not prod or not prod.supplier_prices:
                continue

            primary_sp = prod.supplier_prices[0]
            lt = primary_sp.lead_time_days

            if item.days_of_supply <= (lt * 1.2):
                shortfall = max(0, int(math.ceil((lt - item.days_of_supply) * item.daily_demand_rate)))
                alerts.append(
                    ShortageAlertSchema(
                        product_sku=item.product_sku,
                        product_name=item.product_name,
                        is_critical=item.is_critical,
                        current_available_stock=item.available_quantity,
                        daily_consumption_rate=item.daily_demand_rate,
                        days_until_stockout=item.projected_runout_days,
                        projected_stockout_date=item.projected_stockout_date or (today + timedelta(days=int(item.projected_runout_days))),
                        shortfall_units_projected=shortfall,
                        primary_supplier_code=primary_sp.supplier.code,
                        primary_supplier_lead_time_days=lt,
                        emergency_reorder_required=item.days_of_supply < lt,
                    )
                )

        alerts.sort(key=lambda x: x.days_until_stockout)
        return alerts


inventory_engine = InventoryEngine()
