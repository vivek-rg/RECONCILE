import time
from typing import Dict, Any, List
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Supplier, Product, SupplierPrice, PurchaseOrder
from app.schemas.agent import AgentStepOutputSchema


class DataAgent:
    """
    Data Agent: Ingests incoming trigger events, inspects the knowledge base,
    identifies affected entities, and produces grounded structured facts.
    """

    async def execute(self, session: AsyncSession, scenario_type: str, params: Dict[str, Any]) -> AgentStepOutputSchema:
        start = time.time()
        findings = []
        payload = {}

        if scenario_type in ["PRICE_SHOCK", "DISRUPTION", "CONCENTRATION"]:
            sup_code = params.get("supplier_code", "SUP-001").upper()
            stmt = select(Supplier).where(Supplier.code == sup_code).options(
                selectinload(Supplier.profile),
                selectinload(Supplier.prices).selectinload(SupplierPrice.product),
                selectinload(Supplier.purchase_orders),
            )
            supplier = (await session.execute(stmt)).scalar_one_or_none()
            if not supplier:
                raise ValueError(f"Data Agent: Supplier '{sup_code}' not found.")

            supplied_skus = [sp.product.sku for sp in supplier.prices]
            open_pos = [po.po_number for po in supplier.purchase_orders if po.status != "DELIVERED"]

            payload = {
                "supplier_code": supplier.code,
                "supplier_name": supplier.name,
                "country": supplier.country,
                "region": supplier.region,
                "tier": supplier.tier.value,
                "supplied_skus": supplied_skus,
                "supplied_products_count": len(supplied_skus),
                "open_purchase_orders": open_pos,
                "open_purchase_orders_count": len(open_pos),
                "risk_score_baseline": supplier.profile.overall_risk_score if supplier.profile else 20.0,
            }
            findings.append(f"Identified primary supplier {supplier.name} ({supplier.code}) based in {supplier.country}.")
            findings.append(f"Discovered {len(supplied_skus)} directly supplied SKUs and {len(open_pos)} open purchase orders.")

        elif scenario_type == "DEMAND_SURGE":
            sku = params.get("product_sku", "MCU-32X-PRO").upper()
            stmt = select(Product).where(Product.sku == sku).options(
                selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier),
                selectinload(Product.inventory_records),
            )
            prod = (await session.execute(stmt)).scalar_one_or_none()
            if not prod:
                raise ValueError(f"Data Agent: Product '{sku}' not found.")

            avail_stock = sum(inv.available_quantity for inv in prod.inventory_records)
            payload = {
                "product_sku": prod.sku,
                "product_name": prod.name,
                "standard_cost": prod.standard_cost,
                "is_critical": prod.is_critical,
                "available_stock": avail_stock,
                "qualified_suppliers": [sp.supplier.code for sp in prod.supplier_prices],
            }
            findings.append(f"Identified surge target SKU {prod.sku} ({prod.name}).")
            findings.append(f"Current available inventory across network: {avail_stock:,} units.")

        duration_ms = int((time.time() - start) * 1000)
        return AgentStepOutputSchema(
            agent_name="Data Agent",
            step_order=1,
            status="COMPLETED",
            execution_duration_ms=duration_ms,
            summary=f"Inspected entities for {scenario_type}: extracted grounded baseline parameters.",
            output_payload=payload,
            key_findings=findings,
        )


data_agent = DataAgent()
