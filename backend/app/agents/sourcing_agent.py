import time
from typing import Dict, Any, List
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Product, SupplierPrice, Supplier, SupplierProfile
from app.schemas.agent import AgentStepOutputSchema


class SourcingAgent:
    """
    Sourcing Agent: Discovers alternative qualified suppliers,
    evaluates capacity headroom, lead times, and qualification suitability.
    """

    async def execute(
        self, session: AsyncSession, scenario_type: str, data_output: Dict[str, Any], params: Dict[str, Any]
    ) -> AgentStepOutputSchema:
        start = time.time()
        findings = []
        payload = {}

        target_skus = data_output.get("supplied_skus", [data_output.get("product_sku", "MCU-32X-PRO")])
        excluded_sup = data_output.get("supplier_code")

        stmt = select(Product).where(Product.sku.in_(target_skus)).options(
            selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier).selectinload(Supplier.profile)
        )
        products = (await session.execute(stmt)).scalars().all()

        alts_by_sku = {}
        total_alt_capacity = 0
        qualified_vendors_set = set()

        for p in products:
            sku_alts = []
            for sp in p.supplier_prices:
                sup = sp.supplier
                prof = sup.profile
                if excluded_sup and sup.code == excluded_sup and scenario_type == "DISRUPTION":
                    continue  # Skip disrupted vendor

                avail_cap = prof.available_monthly_capacity_units if prof else 20000
                total_alt_capacity += avail_cap
                qualified_vendors_set.add(sup.code)

                sku_alts.append({
                    "supplier_code": sup.code,
                    "supplier_name": sup.name,
                    "tier": sup.tier.value,
                    "unit_price": sp.unit_price,
                    "lead_time_days": sp.lead_time_days,
                    "risk_score": prof.overall_risk_score if prof else 25.0,
                    "available_capacity": avail_cap,
                })
            alts_by_sku[p.sku] = sku_alts

        payload = {
            "qualified_alternative_vendors": list(qualified_vendors_set),
            "qualified_vendors_count": len(qualified_vendors_set),
            "alternatives_by_sku": alts_by_sku,
            "total_available_network_capacity": total_alt_capacity,
            "sourcing_feasibility": "FEASIBLE" if len(qualified_vendors_set) >= 2 else "CONSTRAINED",
        }

        findings.append(f"Identified {len(qualified_vendors_set)} qualified alternative vendors across target SKUs.")
        findings.append(f"Aggregated available monthly capacity headroom: {total_alt_capacity:,} units.")

        duration_ms = int((time.time() - start) * 1000)
        return AgentStepOutputSchema(
            agent_name="Sourcing Agent",
            step_order=4,
            status="COMPLETED",
            execution_duration_ms=duration_ms,
            summary=f"Sourcing assessment complete: {len(qualified_vendors_set)} viable candidate suppliers identified.",
            output_payload=payload,
            key_findings=findings,
        )


sourcing_agent = SourcingAgent()
