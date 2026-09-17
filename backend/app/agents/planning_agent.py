import time
from typing import Dict, Any, List
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Product, Inventory
from app.schemas.agent import AgentStepOutputSchema


class PlanningAgent:
    """
    Planning Agent: Re-evaluates demand trajectories, inventory runways,
    safety stock thresholds, and flags stockout risk dates.
    """

    async def execute(
        self, session: AsyncSession, scenario_type: str, data_output: Dict[str, Any], params: Dict[str, Any]
    ) -> AgentStepOutputSchema:
        start = time.time()
        findings = []
        payload = {}

        # Inspect SKUs
        target_skus = data_output.get("supplied_skus", [data_output.get("product_sku", "MCU-32X-PRO")])
        stmt = select(Product).where(Product.sku.in_(target_skus)).options(selectinload(Product.inventory_records))
        products = (await session.execute(stmt)).scalars().all()

        sku_runways = {}
        min_runway = 999.0
        total_avail = 0

        for p in products:
            avail = sum(inv.available_quantity for inv in p.inventory_records)
            total_avail += avail
            daily_d = max(1.0, p.target_inventory / 30.0)
            
            # If demand surge, adjust daily consumption
            if scenario_type == "DEMAND_SURGE":
                surge_mult = 1.0 + (params.get("surge_pct", params.get("surge_percentage", 50.0)) / 100.0)
                daily_d = daily_d * surge_mult

            runway_days = round(avail / daily_d, 1)
            sku_runways[p.sku] = runway_days
            min_runway = min(min_runway, runway_days)

        payload = {
            "products_evaluated_count": len(products),
            "total_available_units": total_avail,
            "minimum_runway_days": min_runway if min_runway != 999.0 else 30.0,
            "per_sku_runways": sku_runways,
            "stock_status_verdict": "CRITICAL_DEFICIT" if min_runway < 14.0 else "SUFFICIENT_BUFFER",
        }

        findings.append(f"Evaluated inventory runways across {len(products)} component lines (Total available: {total_avail:,} units).")
        findings.append(f"Minimum inventory runway before stockout: {payload['minimum_runway_days']:.1f} days.")

        duration_ms = int((time.time() - start) * 1000)
        return AgentStepOutputSchema(
            agent_name="Planning Agent",
            step_order=3,
            status="COMPLETED",
            execution_duration_ms=duration_ms,
            summary=f"Inventory planning analysis complete: Minimum runway is {payload['minimum_runway_days']} days.",
            output_payload=payload,
            key_findings=findings,
        )


planning_agent = PlanningAgent()
