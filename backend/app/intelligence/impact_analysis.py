"""Deterministic Impact Analysis & Blast-Radius Engine.

Calculates:
1. Value-at-Risk (VaR): Sum of total_value across all purchase orders impacted by the disruption.
2. Downstream Order Count: Number of active purchase orders at risk.
3. Production Runway Days / Days until stockout based on warehouse safety stock.
4. Priority Score:
   Priority = Severity Weight × Value-at-Risk × Urgency (1 / days_until_stockout)
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.inventory import Inventory
from app.models.disruption_event import DisruptionEvent, AffectedOrder
from app.models.audit_log import AuditLog
from app.intelligence.risk_engine import evaluate_event_risk, SEVERITY_WEIGHTS


def analyze_disruption_impact(
    event_id: str,
    db: Session,
    create_affected_records: bool = True
) -> Dict[str, Any]:
    """Analyze the impact of a disruption event across purchase orders and inventory."""
    event = db.query(DisruptionEvent).filter(DisruptionEvent.id == event_id).first()
    if not event:
        raise ValueError(f"DisruptionEvent with ID '{event_id}' not found.")

    risk_info = evaluate_event_risk(event, db)
    affected_supplier_ids = risk_info["affected_supplier_ids"]

    # 1. Identify affected open purchase orders
    open_pos = db.query(PurchaseOrder).filter(
        PurchaseOrder.supplier_id.in_(affected_supplier_ids),
        PurchaseOrder.status.in_(["placed", "in_transit", "confirmed"])
    ).all()

    total_var = sum(po.total_value for po in open_pos)
    affected_po_ids = [po.id for po in open_pos]

    # 2. Compute stockout runway / production days affected based on inventory
    # Collect product IDs in the affected purchase orders
    affected_product_ids = set()
    for po in open_pos:
        for item in po.items:
            affected_product_ids.add(item.product_id)

    inventory_records = db.query(Inventory).filter(
        Inventory.product_id.in_(list(affected_product_ids))
    ).all() if affected_product_ids else []

    # Estimate average daily burn rate: safety_stock / 14 days baseline
    min_runway_days = 18.0  # default
    for inv in inventory_records:
        daily_burn = max(1.0, inv.safety_stock / 14.0)
        runway = inv.quantity / daily_burn
        if runway < min_runway_days:
            min_runway_days = runway

    min_runway_days = max(1.0, round(min_runway_days, 1))

    # 3. Priority Ranking Formula:
    # Priority = SeverityWeight × Value-at-Risk × Urgency (where Urgency = 30 / runway_days)
    sev_weight = SEVERITY_WEIGHTS.get(event.severity.lower(), 2.0)
    urgency_multiplier = round(30.0 / min_runway_days, 2)
    priority_score = round(sev_weight * (total_var / 1000.0) * urgency_multiplier, 2)

    # 4. Create or update AffectedOrder rows if requested
    now = datetime.now(timezone.utc)
    if create_affected_records and open_pos:
        for po in open_pos:
            existing = db.query(AffectedOrder).filter(
                AffectedOrder.disruption_event_id == event.id,
                AffectedOrder.purchase_order_id == po.id
            ).first()

            if not existing:
                aff = AffectedOrder(
                    disruption_event_id=event.id,
                    purchase_order_id=po.id,
                    detected_at=now,
                    impact_value=po.total_value,
                    status="identified"
                )
                db.add(aff)
        db.commit()

    return {
        "event_id": event.id,
        "event_type": event.type,
        "severity": event.severity,
        "affected_suppliers_count": len(affected_supplier_ids),
        "affected_orders_count": len(open_pos),
        "affected_purchase_order_ids": affected_po_ids,
        "value_at_risk_usd": round(total_var, 2),
        "estimated_runway_days": min_runway_days,
        "urgency_multiplier": urgency_multiplier,
        "priority_score": priority_score,
        "compound_risk_score": risk_info["compound_risk_score"],
    }
