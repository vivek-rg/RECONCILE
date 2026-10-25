"""Multi-Tier Supply Chain Risk Dependency Graph Engine.

Constructs and traverses the end-to-end dependency graph:
Supplier -> Component -> Purchase Order -> Production Line -> Customer Order
to calculate deterministic blast radius, inventory runout, and switching impact.
"""

from typing import Dict, List, Optional, Any, Set
import uuid
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.enterprise import (
    SupplierProfile,
    SupplierCatalog,
    SupplierCatalogItem,
    Component,
    EnterprisePurchaseOrder,
    ProductionLine,
    CustomerOrder,
)
from app.services.pricing_calculation_engine import PricingCalculationEngine


class RiskGraphEngine:
    """Deterministic supply chain graph builder and disruption simulation engine."""

    def __init__(self, db: Optional[Any] = None):
        self.db = db

    def build_dependency_graph(self, organization_id: str) -> Dict[str, Any]:
        """Synchronously builds multi-tier graph topology."""
        if not self.db:
            return {"nodes": [], "links": [], "summary": {"total_nodes": 0, "total_edges": 0}}

        suppliers = self.db.query(SupplierProfile).all()
        components = self.db.query(Component).filter(Component.organization_id == organization_id).all()
        pos = self.db.query(EnterprisePurchaseOrder).filter(EnterprisePurchaseOrder.buyer_org_id == organization_id).all()
        production_lines = self.db.query(ProductionLine).filter(ProductionLine.org_id == organization_id).all()
        customer_orders = self.db.query(CustomerOrder).filter(CustomerOrder.org_id == organization_id).all()

        nodes = []
        links = []

        for s in suppliers:
            nodes.append({"id": f"sup-{s.id}", "entity_id": s.id, "type": "supplier", "label": s.name, "tier": s.tier, "reliability": s.reliability_score})

        for c in components:
            nodes.append({"id": f"comp-{c.id}", "entity_id": c.id, "type": "component", "label": c.name, "category": c.category, "inventory": c.on_hand_inventory})

        for p in pos:
            nodes.append({"id": f"po-{p.id}", "entity_id": p.id, "type": "purchase_order", "label": f"PO {p.po_number}", "amount": p.total_amount, "status": p.status})
            if p.supplier_profile_id:
                links.append({"source": f"sup-{p.supplier_profile_id}", "target": f"po-{p.id}", "relationship": "FULFILLS"})
            if p.component_id:
                links.append({"source": f"po-{p.id}", "target": f"comp-{p.component_id}", "relationship": "REPLENISHES"})

        for pl in production_lines:
            nodes.append({"id": f"line-{pl.id}", "entity_id": pl.id, "type": "production_line", "label": pl.name, "daily_burn": pl.daily_consumption_units})
            links.append({"source": f"comp-{pl.component_id}", "target": f"line-{pl.id}", "relationship": "CONSUMED_BY"})

        for co in customer_orders:
            nodes.append({"id": f"ord-{co.id}", "entity_id": co.id, "type": "customer_order", "label": f"{co.customer_name} ({co.order_number})", "value": co.financial_value})
            links.append({"source": f"comp-{co.component_id}", "target": f"ord-{co.id}", "relationship": "COMMITTED_FOR"})

        return {
            "nodes": nodes,
            "links": links,
            "summary": {
                "total_nodes": len(nodes),
                "total_edges": len(links),
                "suppliers_count": len(suppliers),
                "components_count": len(components),
                "purchase_orders_count": len(pos),
                "production_lines_count": len(production_lines),
                "customer_orders_count": len(customer_orders),
            }
        }

    def simulate_supplier_disruption(self, supplier_id: str, organization_id: str, duration_days: int = 14) -> Dict[str, Any]:
        """Synchronously simulates disruption of a supplier and calculates blast radius."""
        if not self.db:
            return {}

        clean_id = str(supplier_id).replace("sup-", "").strip()
        try:
            target_uuid_obj = uuid.UUID(clean_id)
            target_uuid_str = str(target_uuid_obj)
            target_uuid_hex = target_uuid_obj.hex
        except (ValueError, TypeError, AttributeError):
            # Try searching by supplier name as fallback
            supplier = self.db.query(SupplierProfile).filter(SupplierProfile.name.ilike(f"%{supplier_id}%")).first()
            if not supplier:
                return {}
            target_uuid_str = str(supplier.id)
            target_uuid_hex = target_uuid_str.replace("-", "")

        supplier = self.db.query(SupplierProfile).filter(
            (SupplierProfile.id == target_uuid_str) | (SupplierProfile.id == target_uuid_hex)
        ).first()
        if not supplier:
            return {}

        supplier_id_str = str(supplier.id)
        supplier_id_hex = supplier_id_str.replace("-", "")
        supp_ids = [supplier_id_str, supplier_id_hex]

        # Affected catalog and components
        cat_items = self.db.query(SupplierCatalogItem).filter(SupplierCatalogItem.supplier_profile_id.in_(supp_ids)).all()
        comp_ids = []
        for ci in cat_items:
            comp_ids.append(str(ci.component_id))
            comp_ids.append(str(ci.component_id).replace("-", ""))
        comp_ids = list(set(comp_ids))
        affected_comps = self.db.query(Component).filter(Component.id.in_(comp_ids)).all() if comp_ids else []

        # Affected POs
        affected_pos = self.db.query(EnterprisePurchaseOrder).filter(
            EnterprisePurchaseOrder.supplier_profile_id.in_(supp_ids),
            EnterprisePurchaseOrder.status.in_(["pending_approval", "approved", "acknowledged", "in_transit"])
        ).all()

        # Affected Production lines
        affected_lines = self.db.query(ProductionLine).filter(ProductionLine.component_id.in_(comp_ids)).all() if comp_ids else []

        # Affected Customer Orders
        affected_orders = self.db.query(CustomerOrder).filter(CustomerOrder.component_id.in_(comp_ids)).all() if comp_ids else []

        total_po_val = sum(p.total_amount for p in affected_pos)
        total_order_val = sum(o.financial_value for o in affected_orders)

        # Alternative suppliers
        alt_suppliers = (
            self.db.query(SupplierProfile)
            .filter(~SupplierProfile.id.in_(supp_ids), SupplierProfile.status == "active")
            .limit(3)
            .all()
        )

        return {
            "disrupted_supplier_id": supplier.id,
            "disrupted_supplier_name": supplier.name,
            "disruption_duration_days": duration_days,
            "affected_components": [{"id": c.id, "name": c.name, "on_hand": c.on_hand_inventory} for c in affected_comps],
            "affected_purchase_orders": [{"po_number": p.po_number, "amount": p.total_amount} for p in affected_pos],
            "affected_production_lines": [{"id": l.id, "name": l.name, "daily_burn": l.daily_consumption_units} for l in affected_lines],
            "affected_customer_orders": [{"order_number": o.order_number, "customer": o.customer_name, "value": o.financial_value} for o in affected_orders],
            "financial_exposure": {
                "delayed_po_value": round(total_po_val, 2),
                "at_risk_revenue": round(total_order_val, 2),
                "estimated_switching_cost": 50000.0 if alt_suppliers else 0.0,
            },
            "alternative_suppliers": [{"id": s.id, "name": s.name, "reliability": s.reliability_score} for s in alt_suppliers],
            "recommended_mitigation": "Activate secondary supplier allocations and hedge inventory across in-transit orders.",
        }

    @classmethod
    async def build_dependency_graph_async(cls, db: AsyncSession, org_id: str) -> Dict[str, Any]:
        """Builds graph nodes and directed edges for the organization's supply network."""
        # 1. Fetch entities
        suppliers_res = await db.execute(select(SupplierProfile))
        suppliers = suppliers_res.scalars().all()

        comps_res = await db.execute(select(Component).where(Component.organization_id == org_id))
        components = comps_res.scalars().all()

        pos_res = await db.execute(select(EnterprisePurchaseOrder).where(EnterprisePurchaseOrder.buyer_org_id == org_id))
        pos = pos_res.scalars().all()

        lines_res = await db.execute(select(ProductionLine).where(ProductionLine.org_id == org_id))
        production_lines = lines_res.scalars().all()

        orders_res = await db.execute(select(CustomerOrder).where(CustomerOrder.org_id == org_id))
        customer_orders = orders_res.scalars().all()

        nodes = []
        edges = []

        # Supplier nodes
        for s in suppliers:
            nodes.append({
                "id": f"sup-{s.id}",
                "entity_id": str(s.id),
                "type": "supplier",
                "label": s.name,
                "tier": s.tier,
                "location": s.location,
                "reliability": s.reliability_score,
                "status": s.status,
            })

        # Component nodes
        for c in components:
            nodes.append({
                "id": f"comp-{c.id}",
                "entity_id": str(c.id),
                "type": "component",
                "label": c.name,
                "sku": c.sku,
                "on_hand": c.on_hand_inventory,
                "safety_stock": c.safety_stock_units,
                "criticality": c.criticality,
            })

        # PO nodes
        for p in pos:
            nodes.append({
                "id": f"po-{p.id}",
                "entity_id": str(p.id),
                "type": "purchase_order",
                "label": p.po_number,
                "quantity": p.quantity,
                "amount": p.total_amount,
                "status": p.status,
            })

            # Edge: PO -> Component
            edges.append({
                "source": f"comp-{p.component_id}",
                "target": f"po-{p.id}",
                "relationship": "ORDERED_FOR",
            })
            # Edge: Supplier -> PO
            edges.append({
                "source": f"sup-{p.supplier_profile_id}",
                "target": f"po-{p.id}",
                "relationship": "FULFILLS",
            })

        # Production Line nodes
        for pl in production_lines:
            nodes.append({
                "id": f"line-{pl.id}",
                "entity_id": str(pl.id),
                "type": "production_line",
                "label": pl.name,
                "code": pl.line_code,
                "daily_rate": pl.daily_consumption_units,
                "status": pl.status,
            })
            # Edge: Component -> Production Line
            edges.append({
                "source": f"comp-{pl.component_id}",
                "target": f"line-{pl.id}",
                "relationship": "FEEDS_LINE",
            })

        # Customer Order nodes
        for co in customer_orders:
            nodes.append({
                "id": f"cust-{co.id}",
                "entity_id": str(co.id),
                "type": "customer_order",
                "label": f"{co.customer_name} ({co.order_number})",
                "committed_units": co.committed_units,
                "value": co.financial_value,
                "deadline": co.delivery_deadline.isoformat() if co.delivery_deadline else None,
            })
            # Edge: Component -> Customer Order
            edges.append({
                "source": f"comp-{co.component_id}",
                "target": f"cust-{co.id}",
                "relationship": "COMMITTED_IN",
            })

        return {
            "status": "success",
            "nodes_count": len(nodes),
            "edges_count": len(edges),
            "nodes": nodes,
            "edges": edges,
        }

    @classmethod
    async def simulate_supplier_disruption_async(
        cls,
        db: AsyncSession,
        org_id: str,
        supplier_id: str,
        duration_days: int = 14,
    ) -> Dict[str, Any]:
        """Calculates exact deterministic blast radius when a supplier is disrupted."""
        # 1. Fetch supplier
        supplier = await db.get(SupplierProfile, supplier_id)
        if not supplier:
            raise ValueError(f"Supplier not found with ID: {supplier_id}")

        # 2. Find components supplied by this supplier
        cat_res = await db.execute(
            select(SupplierCatalog, Component)
            .join(Component, SupplierCatalog.component_id == Component.id)
            .where(SupplierCatalog.supplier_profile_id == supplier_id)
        )
        catalog_items = cat_res.all()

        affected_components = []
        total_delayed_po_value = 0.0
        affected_pos = []
        halted_lines = []
        impacted_customer_orders = []
        alternative_sourcing = []

        for cat, comp in catalog_items:
            # Check open POs for this supplier & component
            po_res = await db.execute(
                select(EnterprisePurchaseOrder).where(
                    EnterprisePurchaseOrder.buyer_org_id == org_id,
                    EnterprisePurchaseOrder.supplier_profile_id == supplier_id,
                    EnterprisePurchaseOrder.component_id == comp.id,
                    EnterprisePurchaseOrder.status.in_(["approved", "acknowledged", "in_transit", "pending_approval"]),
                )
            )
            open_pos = po_res.scalars().all()
            for p in open_pos:
                total_delayed_po_value += p.total_amount
                affected_pos.append({
                    "po_number": p.po_number,
                    "quantity": p.quantity,
                    "amount": p.total_amount,
                    "status": p.status,
                })

            # Production lines feeding from this component
            lines_res = await db.execute(
                select(ProductionLine).where(ProductionLine.component_id == comp.id)
            )
            lines = lines_res.scalars().all()

            daily_burn = sum(l.daily_consumption_units for l in lines) or 3500.0
            days_of_runout = round(comp.on_hand_inventory / daily_burn, 1) if daily_burn > 0 else 99.0
            is_halt_threatened = days_of_runout < duration_days

            if is_halt_threatened:
                for l in lines:
                    halted_lines.append({
                        "line_name": l.name,
                        "line_code": l.line_code,
                        "daily_rate": l.daily_consumption_units,
                        "projected_halt_day": int(days_of_runout),
                    })

            # Downstream customer orders
            orders_res = await db.execute(
                select(CustomerOrder).where(CustomerOrder.component_id == comp.id)
            )
            orders = orders_res.scalars().all()
            shortage_estimate = max(0.0, (daily_burn * duration_days) - comp.on_hand_inventory)

            for o in orders:
                if shortage_estimate > 0:
                    impacted_customer_orders.append({
                        "order_number": o.order_number,
                        "customer": o.customer_name,
                        "committed_units": o.committed_units,
                        "revenue_at_risk": o.financial_value,
                        "deadline": o.delivery_deadline.isoformat(),
                    })

            # Find alternative suppliers
            alt_res = await db.execute(
                select(SupplierCatalog, SupplierProfile)
                .join(SupplierProfile, SupplierCatalog.supplier_profile_id == SupplierProfile.id)
                .where(
                    SupplierCatalog.component_id == comp.id,
                    SupplierCatalog.supplier_profile_id != supplier_id,
                )
            )
            alts = alt_res.all()

            for a_cat, a_prof in alts:
                sw = PricingCalculationEngine.calculate_switching_cost(
                    qualification_cost=15000.0 if a_prof.tier != "Tier-1" else 10000.0,
                    tooling_cost=20000.0,
                    logistics_setup=5000.0 if "India" in a_prof.location else 15000.0,
                    testing_certification=10000.0,
                )
                alternative_sourcing.append({
                    "component_name": comp.name,
                    "alternative_supplier": a_prof.name,
                    "unit_price": a_cat.unit_price,
                    "lead_time_days": a_cat.lead_time_days,
                    "monthly_capacity": a_cat.monthly_capacity,
                    "switching_cost": sw["total_switching_cost"],
                })

            affected_components.append({
                "component_id": str(comp.id),
                "component_name": comp.name,
                "sku": comp.sku,
                "on_hand_inventory": comp.on_hand_inventory,
                "daily_consumption_burn": daily_burn,
                "days_until_stockout": days_of_runout,
                "estimated_shortage_units": shortage_estimate,
                "halt_threatened": is_halt_threatened,
            })

        total_customer_revenue_at_risk = sum(o["revenue_at_risk"] for o in impacted_customer_orders)
        min_switching_cost = min((a["switching_cost"] for a in alternative_sourcing), default=0.0)

        total_financial_exposure = total_delayed_po_value + total_customer_revenue_at_risk + min_switching_cost

        return {
            "status": "success",
            "disrupted_supplier": {
                "id": str(supplier.id),
                "name": supplier.name,
                "tier": supplier.tier,
                "location": supplier.location,
            },
            "simulation_duration_days": duration_days,
            "blast_radius": {
                "affected_components_count": len(affected_components),
                "affected_pos_count": len(affected_pos),
                "threatened_production_lines_count": len(halted_lines),
                "impacted_customer_orders_count": len(impacted_customer_orders),
                "total_delayed_po_value": total_delayed_po_value,
                "total_customer_revenue_at_risk": total_customer_revenue_at_risk,
                "min_switching_cost_to_alternative": min_switching_cost,
                "total_financial_exposure": total_financial_exposure,
            },
            "affected_components": affected_components,
            "affected_purchase_orders": affected_pos,
            "threatened_production_lines": halted_lines,
            "impacted_customer_orders": impacted_customer_orders,
            "alternative_sourcing_recommendations": alternative_sourcing[:3],
            "simulated_at": datetime.now(timezone.utc).isoformat(),
        }
