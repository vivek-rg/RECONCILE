import uuid
from datetime import datetime
from typing import List, Dict, Any, Tuple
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
    Shipment,
    ShipmentStatus,
    OrderStatus,
    RiskEvent,
    RiskCategory,
    RiskSeverity,
    RiskStatus,
    ExternalSignal,
    AuditLog,
    AuditAction,
)
from app.schemas.risk import (
    RiskEventSchema,
    SupplyChainRiskSummarySchema,
    RiskCategoryBreakdownSchema,
    RiskScanResponseSchema,
)


class RiskEngine:
    """
    Multi-factor Deterministic & Statistical Supply Chain Risk Engine.
    Evaluates 7 distinct risk dimensions and models downstream risk propagation.
    """

    @staticmethod
    def calculate_composite_score(probability: float, impact: float) -> float:
        """Deterministic risk formula: (0.35 * (prob * 100)) + (0.65 * impact)."""
        score = (0.35 * (probability * 100.0)) + (0.65 * impact)
        return round(max(0.0, min(100.0, score)), 1)

    @staticmethod
    def determine_severity(composite_score: float) -> RiskSeverity:
        if composite_score >= 75.0:
            return RiskSeverity.CRITICAL
        elif composite_score >= 50.0:
            return RiskSeverity.HIGH
        elif composite_score >= 25.0:
            return RiskSeverity.MEDIUM
        return RiskSeverity.LOW

    async def scan_and_evaluate_risks(self, session: AsyncSession) -> RiskScanResponseSchema:
        """Perform a comprehensive supply chain risk scan across all knowledge layers."""
        detected_risks: List[RiskEvent] = []

        # 1. Supplier Operational & Financial Risk Scan
        sup_stmt = select(Supplier).options(
            selectinload(Supplier.profile),
            selectinload(Supplier.prices).selectinload(SupplierPrice.product),
            selectinload(Supplier.purchase_orders),
        )
        suppliers = (await session.execute(sup_stmt)).scalars().all()

        for s in suppliers:
            prof = s.profile
            if not prof:
                continue

            # Financial Distress Risk
            if prof.financial_health_score < 75.0:
                prob = round((100.0 - prof.financial_health_score) / 100.0, 2)
                impact = 70.0
                score = self.calculate_composite_score(prob, impact)
                
                # Model propagation to affected orders
                affected_pos = [po.po_number for po in s.purchase_orders if po.status != OrderStatus.DELIVERED]
                
                risk = RiskEvent(
                    id=str(uuid.uuid4()),
                    title=f"Supplier Financial Health Distress: {s.name}",
                    category=RiskCategory.FINANCIAL_DISTRESS,
                    severity=self.determine_severity(score),
                    status=RiskStatus.DETECTED,
                    probability_score=prob,
                    impact_score=impact,
                    composite_risk_score=score,
                    supplier_id=s.id,
                    description=f"{s.name} ({s.code}) financial health index dropped to {prof.financial_health_score:.1f}/100.",
                    root_cause_explanation="Low liquidity ratio and working capital strain reported in supplier quarterly profiling.",
                    affected_entities={
                        "supplier_code": s.code,
                        "products_affected_count": len(s.prices),
                        "open_orders": affected_pos,
                    },
                )
                detected_risks.append(risk)

            # High Defect Rate / Quality Spike
            if prof.quality_score < 93.0:
                prob = 0.65
                impact = 60.0
                score = self.calculate_composite_score(prob, impact)
                risk = RiskEvent(
                    id=str(uuid.uuid4()),
                    title=f"Elevated Defect Rate in Quality Audits: {s.name}",
                    category=RiskCategory.QUALITY_SPIKE,
                    severity=self.determine_severity(score),
                    status=RiskStatus.DETECTED,
                    probability_score=prob,
                    impact_score=impact,
                    composite_risk_score=score,
                    supplier_id=s.id,
                    description=f"{s.name} quality performance score is {prof.quality_score:.1f}%, indicating elevated PPM defect rate.",
                    root_cause_explanation="Recent batch yield degradation at primary fabrication facility.",
                    affected_entities={"supplier_code": s.code},
                )
                detected_risks.append(risk)

            # Geopolitical Exposure
            if prof.geopolitical_risk_score > 25.0:
                prob = 0.50
                impact = 80.0
                score = self.calculate_composite_score(prob, impact)
                risk = RiskEvent(
                    id=str(uuid.uuid4()),
                    title=f"High Geopolitical & Trade Lane Exposure: {s.country}",
                    category=RiskCategory.GEOPOLITICAL,
                    severity=self.determine_severity(score),
                    status=RiskStatus.DETECTED,
                    probability_score=prob,
                    impact_score=impact,
                    composite_risk_score=score,
                    supplier_id=s.id,
                    description=f"{s.name} is situated in {s.country} ({s.region}) with geopolitical risk score of {prof.geopolitical_risk_score:.1f}.",
                    root_cause_explanation="Regional trade tensions and maritime chokepoint vulnerabilities.",
                    affected_entities={"supplier_code": s.code, "country": s.country},
                )
                detected_risks.append(risk)

        # 2. Single-Source Concentration Scan on Critical Products
        prod_stmt = select(Product).where(Product.is_critical == True).options(
            selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier),
            selectinload(Product.category),
        )
        critical_prods = (await session.execute(prod_stmt)).scalars().all()

        for p in critical_prods:
            if len(p.supplier_prices) <= 2:
                prob = 0.80
                impact = 85.0
                score = self.calculate_composite_score(prob, impact)
                sup_codes = [sp.supplier.code for sp in p.supplier_prices]
                risk = RiskEvent(
                    id=str(uuid.uuid4()),
                    title=f"Critical Single-Source Exposure: {p.sku}",
                    category=RiskCategory.SINGLE_SOURCE_CONCENTRATION,
                    severity=self.determine_severity(score),
                    status=RiskStatus.DETECTED,
                    probability_score=prob,
                    impact_score=impact,
                    composite_risk_score=score,
                    product_id=p.id,
                    description=f"Mission-critical component {p.sku} ({p.name}) has only {len(p.supplier_prices)} qualified suppliers in network.",
                    root_cause_explanation="Strict qualification tolerances and lack of secondary tooling investment.",
                    affected_entities={"product_sku": p.sku, "suppliers": sup_codes},
                )
                detected_risks.append(risk)

        # 3. Logistics & Shipment Delay Scan
        ship_stmt = select(Shipment).where(
            Shipment.status.in_([ShipmentStatus.CUSTOMS_CLEARANCE, ShipmentStatus.DELAYED]),
            Shipment.delay_hours > 12,
        ).options(selectinload(Shipment.order))
        delayed_shipments = (await session.execute(ship_stmt)).scalars().all()

        for ship in delayed_shipments:
            prob = 0.90
            impact = 55.0
            score = self.calculate_composite_score(prob, impact)
            risk = RiskEvent(
                id=str(uuid.uuid4()),
                title=f"Port Customs Dwell & Transit Delay: {ship.tracking_number}",
                category=RiskCategory.DELIVERY_DELAY,
                severity=self.determine_severity(score),
                status=RiskStatus.DETECTED,
                probability_score=prob,
                impact_score=impact,
                composite_risk_score=score,
                description=f"Shipment {ship.tracking_number} delayed by {ship.delay_hours} hours at {ship.current_port_or_checkpoint or 'Transit Port'}.",
                root_cause_explanation="Port container congestion and customs documentation inspection queue.",
                affected_entities={"tracking_number": ship.tracking_number, "carrier": ship.carrier, "delay_hours": ship.delay_hours},
            )
            detected_risks.append(risk)

        # 4. External Signals Disruption Scan
        signals_stmt = select(ExternalSignal).where(ExternalSignal.is_processed == False)
        unprocessed_signals = (await session.execute(signals_stmt)).scalars().all()

        for sig in unprocessed_signals:
            prob = sig.confidence
            impact = 75.0
            score = self.calculate_composite_score(prob, impact)
            risk = RiskEvent(
                id=str(uuid.uuid4()),
                title=f"External Disruption Signal: {sig.headline}",
                category=RiskCategory.WEATHER_NATURAL if "Weather" in sig.source else RiskCategory.PRICE_VOLATILITY,
                severity=self.determine_severity(score),
                status=RiskStatus.DETECTED,
                probability_score=prob,
                impact_score=impact,
                composite_risk_score=score,
                description=sig.headline,
                root_cause_explanation=f"Signal ingested from source '{sig.source}'.",
                affected_entities={"signal_type": sig.signal_type, "payload": sig.raw_payload},
            )
            detected_risks.append(risk)
            sig.is_processed = True

        # Persist new risks into database
        new_count = len(detected_risks)
        session.add_all(detected_risks)

        # Audit entry
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action=AuditAction.RISK_DETECTED,
            actor_type="SYSTEM:RiskEngine",
            entity_type="RISK_ENGINE_SCAN",
            entity_id="SCAN_" + datetime.utcnow().strftime("%Y%m%d_%H%M%S"),
            summary=f"Completed automated risk scan: {new_count} risk events evaluated.",
            metadata_json={"risks_detected_count": new_count},
        )
        session.add(audit)
        await session.commit()

        # Calculate network average risk score
        net_score = round(sum(r.composite_risk_score for r in detected_risks) / max(1, len(detected_risks)), 1)

        return RiskScanResponseSchema(
            status="SUCCESS",
            timestamp=datetime.utcnow(),
            risks_detected=new_count,
            new_risks_created=new_count,
            network_risk_score=net_score,
            summary=f"Evaluated {len(suppliers)} suppliers, {len(critical_prods)} critical SKUs, and active logistics lanes. Detected {new_count} actionable risk signals.",
        )

    async def get_risk_summary(self, session: AsyncSession) -> SupplyChainRiskSummarySchema:
        """Aggregate executive supply chain risk overview."""
        stmt = (
            select(RiskEvent)
            .where(RiskEvent.status.in_([RiskStatus.DETECTED, RiskStatus.EVALUATING, RiskStatus.MITIGATING]))
            .order_by(RiskEvent.composite_risk_score.desc())
        )
        risks = (await session.execute(stmt)).scalars().all()

        total = len(risks)
        critical_count = sum(1 for r in risks if r.severity == RiskSeverity.CRITICAL)
        high_count = sum(1 for r in risks if r.severity == RiskSeverity.HIGH)
        avg_score = round(sum(r.composite_risk_score for r in risks) / max(1, total), 1)

        if avg_score >= 70.0:
            level = "CRITICAL"
        elif avg_score >= 50.0:
            level = "ELEVATED"
        elif avg_score >= 30.0:
            level = "MODERATE"
        else:
            level = "LOW"

        # Group by category
        cat_map: Dict[RiskCategory, List[RiskEvent]] = {}
        for r in risks:
            cat_map.setdefault(r.category, []).append(r)

        breakdowns = []
        for cat, items in cat_map.items():
            cat_avg = round(sum(i.composite_risk_score for i in items) / len(items), 1)
            max_sev = max(items, key=lambda x: x.composite_risk_score).severity
            breakdowns.append(
                RiskCategoryBreakdownSchema(
                    category=cat,
                    count=len(items),
                    average_score=cat_avg,
                    max_severity=max_sev,
                )
            )

        top_risk_schemas = []
        for r in risks[:10]:
            top_risk_schemas.append(
                RiskEventSchema(
                    id=r.id,
                    title=r.title,
                    category=r.category,
                    severity=r.severity,
                    status=r.status,
                    probability_score=r.probability_score,
                    impact_score=r.impact_score,
                    composite_risk_score=r.composite_risk_score,
                    supplier_id=r.supplier_id,
                    product_id=r.product_id,
                    description=r.description,
                    root_cause_explanation=r.root_cause_explanation,
                    affected_entities=r.affected_entities or {},
                    detected_at=r.detected_at,
                )
            )

        return SupplyChainRiskSummarySchema(
            overall_network_risk_score=avg_score,
            risk_level=level,
            total_active_risks=total,
            critical_risks_count=critical_count,
            high_risks_count=high_count,
            suppliers_at_risk_count=len({r.supplier_id for r in risks if r.supplier_id}),
            critical_products_exposed_count=len({r.product_id for r in risks if r.product_id}),
            categories_breakdown=breakdowns,
            top_risks=top_risk_schemas,
        )


risk_engine = RiskEngine()
