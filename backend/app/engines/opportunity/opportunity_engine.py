import uuid
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (
    Supplier,
    SupplierProfile,
    Product,
    ProductCategory,
    SupplierPrice,
    Inventory,
    Opportunity,
    OpportunityType,
    OpportunityStatus,
    AuditLog,
    AuditAction,
)
from app.schemas.opportunity import (
    OpportunitySchema,
    OpportunitySummarySchema,
    OpportunityTypeBreakdownSchema,
    OpportunityScanResponseSchema,
)


class OpportunityEngine:
    """
    Supply Chain Optimization & Opportunity Discovery Engine.
    Identifies cost-saving switching, diversification, and inventory optimization opportunities.
    """

    async def scan_and_identify_opportunities(self, session: AsyncSession) -> OpportunityScanResponseSchema:
        """Scan product catalog and supplier network to discover cost and risk optimization opportunities."""
        discovered: List[Opportunity] = []

        # 1. Cost-Saving & Supplier Switching Scan
        prod_stmt = select(Product).options(
            selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier).selectinload(Supplier.profile),
            selectinload(Product.category),
            selectinload(Product.inventory_records),
        )
        products = (await session.execute(prod_stmt)).scalars().all()

        for prod in products:
            if len(prod.supplier_prices) < 2:
                continue

            # Sort prices ascending
            sorted_prices = sorted(prod.supplier_prices, key=lambda x: x.unit_price)
            cheapest_sp = sorted_prices[0]
            incumbent_sp = sorted_prices[-1]  # Highest priced or baseline incumbent

            price_diff = incumbent_sp.unit_price - cheapest_sp.unit_price
            if price_diff > 0.05:  # Noticeable unit difference
                annual_vol = max(1000, prod.target_inventory * 4)
                projected_annual_savings = round(price_diff * annual_vol, 2)

                if projected_annual_savings >= 5000.0:
                    alt_sup = cheapest_sp.supplier
                    alt_prof = alt_sup.profile
                    inc_sup = incumbent_sp.supplier
                    inc_prof = inc_sup.profile

                    # Assess confidence
                    confidence = 0.85
                    if alt_prof and alt_prof.operational_reliability >= 92.0:
                        confidence += 0.08
                    if alt_prof and alt_prof.overall_risk_score > 35.0:
                        confidence -= 0.12

                    opp = Opportunity(
                        id=str(uuid.uuid4()),
                        title=f"Supplier Switching Cost Optimization: {prod.sku}",
                        type=OpportunityType.COST_SAVING,
                        status=OpportunityStatus.IDENTIFIED,
                        estimated_annual_savings=projected_annual_savings,
                        currency="USD",
                        confidence_score=round(max(0.5, min(0.98, confidence)), 2),
                        implementation_effort="LOW" if cheapest_sp.min_quantity <= 500 else "MEDIUM",
                        primary_supplier_id=inc_sup.id,
                        target_supplier_id=alt_sup.id,
                        product_id=prod.id,
                        description=(
                            f"Reallocate volume for {prod.name} ({prod.sku}) from {inc_sup.name} "
                            f"(${incumbent_sp.unit_price:.2f}) to {alt_sup.name} (${cheapest_sp.unit_price:.2f}). "
                            f"Projected annual savings: ${projected_annual_savings:,.2f}."
                        ),
                        risk_tradeoff_notes=(
                            f"Risk delta: {alt_prof.overall_risk_score - inc_prof.overall_risk_score:+.1f} pts. "
                            f"Lead time delta: {cheapest_sp.lead_time_days - incumbent_sp.lead_time_days:+d} days."
                        ),
                        details={
                            "product_sku": prod.sku,
                            "incumbent_supplier": inc_sup.code,
                            "incumbent_price": incumbent_sp.unit_price,
                            "target_supplier": alt_sup.code,
                            "target_price": cheapest_sp.unit_price,
                            "unit_savings": round(price_diff, 2),
                            "annual_volume": annual_vol,
                        },
                    )
                    discovered.append(opp)

        # 2. Critical Single-Source Diversification Opportunities
        for prod in products:
            if prod.is_critical and len(prod.supplier_prices) <= 2:
                opp = Opportunity(
                    id=str(uuid.uuid4()),
                    title=f"Supplier Diversification for Mission-Critical Component: {prod.sku}",
                    type=OpportunityType.DIVERSIFICATION,
                    status=OpportunityStatus.IDENTIFIED,
                    estimated_annual_savings=15000.0,  # Estimated risk-mitigation value
                    currency="USD",
                    confidence_score=0.92,
                    implementation_effort="MEDIUM",
                    product_id=prod.id,
                    description=(
                        f"Qualify an additional backup supplier for critical SKU {prod.sku} ({prod.name}). "
                        f"Currently only {len(prod.supplier_prices)} suppliers qualified, exceeding risk policy limits."
                    ),
                    risk_tradeoff_notes="Significantly reduces single-point-of-failure exposure during regional plant disruptions.",
                    details={"product_sku": prod.sku, "category": prod.category.name if prod.category else ""},
                )
                discovered.append(opp)

        # 3. Inventory Optimization (Excess Holding Cost Reduction)
        for prod in products:
            for inv in prod.inventory_records:
                if inv.days_of_supply > 50.0:
                    excess_units = max(0, inv.quantity_on_hand - int(prod.target_inventory * 1.2))
                    holding_cost_rate = (inv.inventory_holding_cost_annual_pct or 18.0) / 100.0
                    carrying_savings = round(excess_units * prod.standard_cost * holding_cost_rate, 2)

                    if carrying_savings > 1000.0:
                        opp = Opportunity(
                            id=str(uuid.uuid4()),
                            title=f"Inventory Rebalancing & Holding Cost Reduction: {prod.sku}",
                            type=OpportunityType.INVENTORY_OPTIMIZATION,
                            status=OpportunityStatus.IDENTIFIED,
                            estimated_annual_savings=carrying_savings,
                            currency="USD",
                            confidence_score=0.95,
                            implementation_effort="LOW",
                            product_id=prod.id,
                            description=(
                                f"Inventory for {prod.sku} stands at {inv.days_of_supply:.1f} days of supply. "
                                f"Moderating reorder quantities will release ~${carrying_savings:,.2f} in annual working capital holding costs."
                            ),
                            risk_tradeoff_notes="Inventory buffer remains comfortably above mandatory safety stock.",
                            details={"days_of_supply": inv.days_of_supply, "excess_units": excess_units},
                        )
                        discovered.append(opp)

        # Persist discovered opportunities
        session.add_all(discovered)

        # Audit entry
        total_savings = sum(o.estimated_annual_savings for o in discovered)
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action=AuditAction.OPPORTUNITY_IDENTIFIED,
            actor_type="SYSTEM:OpportunityEngine",
            entity_type="OPPORTUNITY_SCAN",
            entity_id="OPP_" + datetime.utcnow().strftime("%Y%m%d_%H%M%S"),
            summary=f"Discovered {len(discovered)} supply chain opportunities representing ${total_savings:,.2f} in potential value.",
            metadata_json={"opportunities_count": len(discovered), "total_savings_usd": total_savings},
        )
        session.add(audit)
        await session.commit()

        return OpportunityScanResponseSchema(
            status="SUCCESS",
            timestamp=datetime.utcnow(),
            opportunities_found=len(discovered),
            new_opportunities_created=len(discovered),
            total_potential_savings_usd=round(total_savings, 2),
            summary=f"Identified {len(discovered)} actionable opportunities across cost-saving, diversification, and inventory optimization.",
        )

    async def get_opportunity_summary(self, session: AsyncSession) -> OpportunitySummarySchema:
        """Get summarized opportunity pipeline."""
        stmt = (
            select(Opportunity)
            .where(Opportunity.status.in_([OpportunityStatus.IDENTIFIED, OpportunityStatus.ANALYZING, OpportunityStatus.RECOMMENDED]))
            .order_by(Opportunity.estimated_annual_savings.desc())
        )
        opps = (await session.execute(stmt)).scalars().all()

        total = len(opps)
        total_savings = sum(o.estimated_annual_savings for o in opps)
        avg_conf = round(sum(o.confidence_score for o in opps) / max(1, total), 2) if total > 0 else 0.0
        high_conf = sum(1 for o in opps if o.confidence_score >= 0.85)

        # Group by type
        type_map: Dict[OpportunityType, List[Opportunity]] = {}
        for o in opps:
            type_map.setdefault(o.type, []).append(o)

        breakdowns = [
            OpportunityTypeBreakdownSchema(
                type=t,
                count=len(items),
                total_savings=round(sum(i.estimated_annual_savings for i in items), 2),
            )
            for t, items in type_map.items()
        ]

        top_schemas = [
            OpportunitySchema(
                id=o.id,
                title=o.title,
                type=o.type,
                status=o.status,
                estimated_annual_savings=o.estimated_annual_savings,
                currency=o.currency,
                confidence_score=o.confidence_score,
                implementation_effort=o.implementation_effort,
                primary_supplier_id=o.primary_supplier_id,
                target_supplier_id=o.target_supplier_id,
                product_id=o.product_id,
                description=o.description,
                risk_tradeoff_notes=o.risk_tradeoff_notes,
                details=o.details or {},
                created_at=o.created_at,
            )
            for o in opps[:10]
        ]

        return OpportunitySummarySchema(
            total_opportunities=total,
            total_projected_annual_savings_usd=round(total_savings, 2),
            average_confidence_score=avg_conf,
            high_confidence_opportunities_count=high_conf,
            types_breakdown=breakdowns,
            top_opportunities=top_schemas,
        )


opportunity_engine = OpportunityEngine()
