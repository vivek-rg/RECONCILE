"""Supplier Outcome Tracking & Reliability Feedback Loop.

Demonstrates the feedback mechanism:
When a purchase order is delivered, records actual performance (on-time delivery, quoted price adherence)
and recalculates the supplier's reliability score via exponential moving average:
new_score = alpha * outcome_score + (1 - alpha) * current_score

Data Provenance: Tagged 'simulated' to maintain honest data scoping until multi-year production data is available.
"""

from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.supplier import Supplier
from app.models.purchase_order import PurchaseOrder
from app.models.audit_log import AuditLog


def record_order_delivery_outcome(
    po_id: str,
    delivered_on_time: bool,
    delivered_at_quoted_price: bool,
    quality_passed: bool,
    db: Session,
    alpha: float = 0.15,
    actor: str = "RECEIVING_INSPECTION"
) -> Dict[str, Any]:
    """Record delivery outcome and update supplier reliability score."""
    po = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id).first()
    if not po:
        raise ValueError(f"PurchaseOrder '{po_id}' not found.")

    supplier = db.query(Supplier).filter(Supplier.id == po.supplier_id).first()
    if not supplier:
        raise ValueError(f"Supplier '{po.supplier_id}' not found.")

    # Calculate single delivery performance score (0.0 to 1.0)
    score_components = [
        1.0 if delivered_on_time else 0.0,
        1.0 if delivered_at_quoted_price else 0.2,
        1.0 if quality_passed else 0.0,
    ]
    cycle_score = sum(score_components) / len(score_components)

    old_reliability = float(supplier.reliability_score)
    new_reliability = round((alpha * cycle_score) + ((1.0 - alpha) * old_reliability), 3)

    # Update supplier reliability score in DB
    supplier.reliability_score = new_reliability
    po.status = "delivered"

    now = datetime.now(timezone.utc)
    audit = AuditLog(
        actor=actor,
        description=(
            f"[FEEDBACK LOOP - SIMULATED] Recorded outcome for PO '{po.id}' on supplier '{supplier.name}'. "
            f"On-Time: {delivered_on_time}, Quoted Price: {delivered_at_quoted_price}, Quality: {quality_passed}. "
            f"Updated reliability: {old_reliability:.3f} -> {new_reliability:.3f}."
        ),
        timestamp=now
    )
    db.add(audit)
    db.commit()
    db.refresh(supplier)

    return {
        "po_id": po.id,
        "supplier_id": supplier.id,
        "supplier_name": supplier.name,
        "cycle_performance_score": round(cycle_score, 2),
        "previous_reliability_score": old_reliability,
        "updated_reliability_score": new_reliability,
        "data_provenance": "simulated",
        "updated_at": now.isoformat()
    }
