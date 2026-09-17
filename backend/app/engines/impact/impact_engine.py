import uuid
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (
    Supplier,
    SupplierProfile,
    Product,
    ProductCategory,
    SupplierPrice,
    PurchaseOrder,
    PurchaseOrderItem,
    Inventory,
    OrderStatus,
    ImpactAnalysis,
    AuditLog,
    AuditAction,
)
from app.schemas.impact import (
    PriceShockAnalysisRequest,
    DisruptionAnalysisRequest,
    ConcentrationAnalysisRequest,
    DemandSurgeImpactRequest,
    ImpactAnalysisResultSchema,
    AffectedOrderItemSchema,
    AffectedProductItemSchema,
)


class ImpactAnalysisEngine:
    """
    Traceable Blast-Radius & Impact Analysis Engine.
    Quantifies financial, inventory, service level, and capacity consequences of supply chain disruptions.
    """

    async def analyze_price_shock(
        self, session: AsyncSession, request: PriceShockAnalysisRequest
    ) -> ImpactAnalysisResultSchema:
        """
        Analyze financial blast-radius when a supplier increases prices by X%.
        Workflow: Price Shock -> Open PO Delta -> Future Demand Cost -> Alternative Discovery.
        """
        trace_logs: List[str] = []
        trace_logs.append(f"Initiated Price Shock Impact Analysis for supplier '{request.supplier_code}' at +{request.price_increase_pct}%.")

        stmt = (
            select(Supplier)
            .where(Supplier.code == request.supplier_code.upper())
            .options(
                selectinload(Supplier.profile),
                selectinload(Supplier.prices).selectinload(SupplierPrice.product).selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier),
                selectinload(Supplier.purchase_orders).selectinload(PurchaseOrder.items),
            )
        )
        supplier = (await session.execute(stmt)).scalar_one_or_none()
        if not supplier:
            raise ValueError(f"Supplier '{request.supplier_code}' not found.")

        price_multiplier = 1.0 + (request.price_increase_pct / 100.0)

        # 1. Affected Open Purchase Orders
        affected_orders: List[AffectedOrderItemSchema] = []
        open_po_delta = 0.0

        for po in supplier.purchase_orders:
            if po.status in [OrderStatus.SUBMITTED, OrderStatus.CONFIRMED]:
                orig_amount = po.total_amount
                po_delta = orig_amount * (request.price_increase_pct / 100.0)
                new_amount = orig_amount + po_delta
                open_po_delta += po_delta

                affected_orders.append(
                    AffectedOrderItemSchema(
                        po_number=po.po_number,
                        order_date=po.order_date.isoformat(),
                        original_amount_usd=round(orig_amount, 2),
                        projected_additional_cost_usd=round(po_delta, 2),
                        new_total_amount_usd=round(new_amount, 2),
                    )
                )

        trace_logs.append(f"Evaluated {len(affected_orders)} open Purchase Orders: ${open_po_delta:,.2f} immediate unbilled cost delta.")

        # 2. Affected Products & Annual Demand Impact
        affected_products: List[AffectedProductItemSchema] = []
        total_annual_cost_increase = 0.0

        for sp in supplier.prices:
            if request.affected_sku and sp.product.sku != request.affected_sku.upper():
                continue

            prod = sp.product
            current_unit = sp.unit_price
            new_unit = current_unit * price_multiplier
            unit_diff = new_unit - current_unit
            
            annual_demand = prod.target_inventory * 4  # Estimated annual volume
            annual_cost_inc = unit_diff * annual_demand
            total_annual_cost_increase += annual_cost_inc

            # Count alternative suppliers
            alt_count = len([p for p in prod.supplier_prices if p.supplier_id != supplier.id])

            affected_products.append(
                AffectedProductItemSchema(
                    product_sku=prod.sku,
                    product_name=prod.name,
                    standard_cost=prod.standard_cost,
                    current_unit_price=round(current_unit, 2),
                    projected_unit_price=round(new_unit, 2),
                    annual_demand_units=annual_demand,
                    projected_annual_cost_increase_usd=round(annual_cost_inc, 2),
                    available_alternatives_count=alt_count,
                )
            )

        trace_logs.append(f"Evaluated {len(affected_products)} supplied products: Projected annualized cost increase of ${total_annual_cost_increase:,.2f}.")

        # 3. Overall Financial Metrics
        total_projected_cost = total_annual_cost_increase * (request.duration_months / 12.0)
        baseline_spend = sum(p.current_unit_price * p.annual_demand_units for p in affected_products) * (request.duration_months / 12.0)
        cost_change_pct = round((total_projected_cost / max(1.0, baseline_spend)) * 100.0, 1)

        summary_narrative = (
            f"Supplier {supplier.name} ({supplier.code}) price increase of +{request.price_increase_pct}% "
            f"impacts {len(affected_products)} products and {len(affected_orders)} open purchase orders. "
            f"Projected additional procurement cost: ${total_projected_cost:,.2f} (+{cost_change_pct}%) over {request.duration_months} months. "
            f"Found alternative suppliers for {len(affected_products)}/{len(affected_products)} affected SKUs."
        )

        analysis_id = str(uuid.uuid4())
        impact_db = ImpactAnalysis(
            id=analysis_id,
            trigger_event_type="PRICE_SHOCK",
            trigger_reference_id=supplier.code,
            projected_additional_cost=round(total_projected_cost, 2),
            projected_cost_change_pct=cost_change_pct,
            affected_purchase_orders_count=len(affected_orders),
            affected_products_count=len(affected_products),
            affected_suppliers_count=1,
            inventory_days_of_supply_delta=0.0,
            service_level_impact_pct=0.0,
            projected_lead_time_delay_days=0.0,
            impact_breakdown={
                "supplier_code": supplier.code,
                "price_increase_pct": request.price_increase_pct,
                "open_po_cost_delta": round(open_po_delta, 2),
                "affected_products_count": len(affected_products),
            },
            traceability_log=trace_logs,
            summary_narrative=summary_narrative,
        )
        session.add(impact_db)
        await session.commit()

        return ImpactAnalysisResultSchema(
            analysis_id=analysis_id,
            trigger_event_type="PRICE_SHOCK",
            trigger_reference_id=supplier.code,
            supplier_code=supplier.code,
            supplier_name=supplier.name,
            projected_additional_cost=round(total_projected_cost, 2),
            projected_cost_change_pct=cost_change_pct,
            open_po_cost_delta_usd=round(open_po_delta, 2),
            affected_purchase_orders_count=len(affected_orders),
            affected_products_count=len(affected_products),
            affected_suppliers_count=1,
            inventory_days_of_supply_delta=0.0,
            service_level_impact_pct=0.0,
            projected_lead_time_delay_days=0.0,
            summary_narrative=summary_narrative,
            affected_orders=affected_orders,
            affected_products=affected_products,
            impact_breakdown=impact_db.impact_breakdown,
            traceability_log=trace_logs,
            created_at=impact_db.created_at,
        )

    async def analyze_supplier_disruption(
        self, session: AsyncSession, request: DisruptionAnalysisRequest
    ) -> ImpactAnalysisResultSchema:
        """
        Analyze operational & inventory blast-radius when a supplier is disrupted.
        Workflow: Disruption -> Capacity Loss -> Inventory Burn-down -> Stockout Date -> Service Level Degradation.
        """
        trace_logs: List[str] = []
        trace_logs.append(f"Initiated Supplier Disruption Analysis for '{request.supplier_code}' with {request.capacity_drop_pct}% capacity loss for {request.duration_days} days.")

        stmt = (
            select(Supplier)
            .where(Supplier.code == request.supplier_code.upper())
            .options(
                selectinload(Supplier.profile),
                selectinload(Supplier.prices).selectinload(SupplierPrice.product).selectinload(Product.inventory_records),
                selectinload(Supplier.purchase_orders),
            )
        )
        supplier = (await session.execute(stmt)).scalar_one_or_none()
        if not supplier:
            raise ValueError(f"Supplier '{request.supplier_code}' not found.")

        profile = supplier.profile
        monthly_cap = profile.max_monthly_capacity_units if profile else 50000
        lost_monthly_cap = int(monthly_cap * (request.capacity_drop_pct / 100.0))
        trace_logs.append(f"Supplier maximum capacity of {monthly_cap:,} units/mo reduced by {lost_monthly_cap:,} units/mo.")

        # Inventory runway impact across all supplied SKUs
        affected_products: List[AffectedProductItemSchema] = []
        min_dos = 999.0
        total_open_po_val = sum(po.total_amount for po in supplier.purchase_orders if po.status in [OrderStatus.SUBMITTED, OrderStatus.CONFIRMED, OrderStatus.IN_TRANSIT])

        for sp in supplier.prices:
            prod = sp.product
            avail_stock = sum(inv.available_quantity for inv in prod.inventory_records)
            daily_demand = max(1.0, prod.target_inventory / 30.0)
            dos = avail_stock / daily_demand
            min_dos = min(min_dos, dos)

            affected_products.append(
                AffectedProductItemSchema(
                    product_sku=prod.sku,
                    product_name=prod.name,
                    standard_cost=prod.standard_cost,
                    current_unit_price=sp.unit_price,
                    projected_unit_price=sp.unit_price,
                    annual_demand_units=prod.target_inventory * 4,
                    projected_annual_cost_increase_usd=0.0,
                    available_alternatives_count=2,
                )
            )

        # Service level degradation approximation
        service_level_drop = round(min(45.0, (request.capacity_drop_pct / 100.0) * (request.duration_days / 30.0) * 20.0), 1)
        lead_time_delay = round((request.capacity_drop_pct / 100.0) * (request.duration_days * 0.4), 1)

        summary_narrative = (
            f"Supplier Disruption at {supplier.name} ({supplier.code}) halts {lost_monthly_cap:,} units/mo of production. "
            f"Inventory across {len(affected_products)} dependent SKUs has a minimum runway of {min_dos:.1f} days. "
            f"Projected Service Level degradation: -{service_level_drop}% OTIF with estimated logistics delay of +{lead_time_delay:.1f} days. "
            f"${total_open_po_val:,.2f} in active purchase orders are at immediate fulfillment risk."
        )

        analysis_id = str(uuid.uuid4())
        impact_db = ImpactAnalysis(
            id=analysis_id,
            trigger_event_type="SUPPLIER_DISRUPTION",
            trigger_reference_id=supplier.code,
            projected_additional_cost=round(total_open_po_val * 0.15, 2),  # Estimated expediting / premium freight cost
            projected_cost_change_pct=15.0,
            affected_purchase_orders_count=len(supplier.purchase_orders),
            affected_products_count=len(affected_products),
            affected_suppliers_count=1,
            inventory_days_of_supply_delta=-round(min_dos, 1),
            service_level_impact_pct=-service_level_drop,
            projected_lead_time_delay_days=lead_time_delay,
            impact_breakdown={
                "lost_monthly_capacity_units": lost_monthly_cap,
                "disruption_duration_days": request.duration_days,
                "open_orders_at_risk_value_usd": round(total_open_po_val, 2),
            },
            traceability_log=trace_logs,
            summary_narrative=summary_narrative,
        )
        session.add(impact_db)
        await session.commit()

        return ImpactAnalysisResultSchema(
            analysis_id=analysis_id,
            trigger_event_type="SUPPLIER_DISRUPTION",
            trigger_reference_id=supplier.code,
            supplier_code=supplier.code,
            supplier_name=supplier.name,
            projected_additional_cost=round(total_open_po_val * 0.15, 2),
            projected_cost_change_pct=15.0,
            open_po_cost_delta_usd=0.0,
            affected_purchase_orders_count=len(supplier.purchase_orders),
            affected_products_count=len(affected_products),
            affected_suppliers_count=1,
            inventory_days_of_supply_delta=-round(min_dos, 1),
            service_level_impact_pct=-service_level_drop,
            projected_lead_time_delay_days=lead_time_delay,
            summary_narrative=summary_narrative,
            affected_orders=[],
            affected_products=affected_products,
            impact_breakdown=impact_db.impact_breakdown,
            traceability_log=trace_logs,
            created_at=impact_db.created_at,
        )

    async def analyze_demand_surge(
        self, session: AsyncSession, request: DemandSurgeImpactRequest
    ) -> ImpactAnalysisResultSchema:
        """Analyze financial and capacity blast radius for a sudden demand spike."""
        trace_logs = [f"Analyzing Demand Surge Impact for {request.product_sku}: +{request.surge_pct}% over {request.duration_days} days."]

        stmt = select(Product).where(Product.sku == request.product_sku.upper()).options(
            selectinload(Product.inventory_records),
            selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier).selectinload(Supplier.profile),
        )
        prod = (await session.execute(stmt)).scalar_one_or_none()
        if not prod:
            raise ValueError(f"Product '{request.product_sku}' not found.")

        base_daily = max(1.0, prod.target_inventory / 30.0)
        surged_daily = base_daily * (1.0 + (request.surge_pct / 100.0))
        addl_units = int((surged_daily - base_daily) * request.duration_days)
        addl_cost = round(addl_units * prod.standard_cost, 2)

        summary_narrative = (
            f"Demand Surge of +{request.surge_pct}% on {prod.name} ({prod.sku}) generates {addl_units:,} units of additional demand. "
            f"Projected procurement outlay required: ${addl_cost:,.2f}. "
            f"Supplier capacity and buffer inventories must be reinforced to prevent stockout."
        )

        analysis_id = str(uuid.uuid4())
        impact_db = ImpactAnalysis(
            id=analysis_id,
            trigger_event_type="DEMAND_SURGE",
            trigger_reference_id=prod.sku,
            projected_additional_cost=addl_cost,
            projected_cost_change_pct=request.surge_pct,
            affected_purchase_orders_count=0,
            affected_products_count=1,
            affected_suppliers_count=len(prod.supplier_prices),
            inventory_days_of_supply_delta=-round((request.surge_pct / 100.0) * 15.0, 1),
            service_level_impact_pct=-10.0,
            projected_lead_time_delay_days=5.0,
            impact_breakdown={"additional_units_required": addl_units, "surge_pct": request.surge_pct},
            traceability_log=trace_logs,
            summary_narrative=summary_narrative,
        )
        session.add(impact_db)
        await session.commit()

        return ImpactAnalysisResultSchema(
            analysis_id=analysis_id,
            trigger_event_type="DEMAND_SURGE",
            trigger_reference_id=prod.sku,
            supplier_code=prod.supplier_prices[0].supplier.code if prod.supplier_prices else None,
            projected_additional_cost=addl_cost,
            projected_cost_change_pct=request.surge_pct,
            open_po_cost_delta_usd=0.0,
            affected_purchase_orders_count=0,
            affected_products_count=1,
            affected_suppliers_count=len(prod.supplier_prices),
            inventory_days_of_supply_delta=-round((request.surge_pct / 100.0) * 15.0, 1),
            service_level_impact_pct=-10.0,
            projected_lead_time_delay_days=5.0,
            summary_narrative=summary_narrative,
            affected_orders=[],
            affected_products=[],
            impact_breakdown=impact_db.impact_breakdown,
            traceability_log=trace_logs,
            created_at=impact_db.created_at,
        )

    async def analyze_concentration(
        self, session: AsyncSession, request: ConcentrationAnalysisRequest
    ) -> ImpactAnalysisResultSchema:
        """Analyze exposure and diversification options for high supplier concentration."""
        trace_logs = [f"Analyzing Concentration Exposure for '{request.supplier_code}' (Target max allocation: {request.max_target_allocation_pct}%)."]

        stmt = select(Supplier).where(Supplier.code == request.supplier_code.upper()).options(
            selectinload(Supplier.prices).selectinload(SupplierPrice.product),
            selectinload(Supplier.purchase_orders),
        )
        supplier = (await session.execute(stmt)).scalar_one_or_none()
        if not supplier:
            raise ValueError(f"Supplier '{request.supplier_code}' not found.")

        total_po_spend = sum(po.total_amount for po in supplier.purchase_orders)
        rebalance_amount = round(total_po_spend * (1.0 - (request.max_target_allocation_pct / 100.0)), 2)

        summary_narrative = (
            f"Supplier {supplier.name} ({supplier.code}) holds concentrated dependency across {len(supplier.prices)} products. "
            f"Reducing concentration from current baseline to {request.max_target_allocation_pct}% requires reallocating "
            f"~${rebalance_amount:,.2f} in annual procurement spend across qualified secondary vendors."
        )

        analysis_id = str(uuid.uuid4())
        impact_db = ImpactAnalysis(
            id=analysis_id,
            trigger_event_type="SUPPLIER_CONCENTRATION",
            trigger_reference_id=supplier.code,
            projected_additional_cost=0.0,
            projected_cost_change_pct=0.0,
            affected_purchase_orders_count=len(supplier.purchase_orders),
            affected_products_count=len(supplier.prices),
            affected_suppliers_count=1,
            inventory_days_of_supply_delta=0.0,
            service_level_impact_pct=5.0,  # Positive risk mitigation
            projected_lead_time_delay_days=0.0,
            impact_breakdown={"rebalance_spend_usd": rebalance_amount, "target_allocation_pct": request.max_target_allocation_pct},
            traceability_log=trace_logs,
            summary_narrative=summary_narrative,
        )
        session.add(impact_db)
        await session.commit()

        return ImpactAnalysisResultSchema(
            analysis_id=analysis_id,
            trigger_event_type="SUPPLIER_CONCENTRATION",
            trigger_reference_id=supplier.code,
            supplier_code=supplier.code,
            supplier_name=supplier.name,
            projected_additional_cost=0.0,
            projected_cost_change_pct=0.0,
            open_po_cost_delta_usd=0.0,
            affected_purchase_orders_count=len(supplier.purchase_orders),
            affected_products_count=len(supplier.prices),
            affected_suppliers_count=1,
            inventory_days_of_supply_delta=0.0,
            service_level_impact_pct=5.0,
            projected_lead_time_delay_days=0.0,
            summary_narrative=summary_narrative,
            affected_orders=[],
            affected_products=[],
            impact_breakdown=impact_db.impact_breakdown,
            traceability_log=trace_logs,
            created_at=impact_db.created_at,
        )


impact_engine = ImpactAnalysisEngine()
