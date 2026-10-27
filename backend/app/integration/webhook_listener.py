"""External Webhook listener for real-time price changes, capacity updates, and disruption alerts."""

from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.supplier import Supplier, SupplierProduct
from app.models.disruption_event import DisruptionEvent
from app.models.audit_log import AuditLog


def process_webhook_event(payload: Dict[str, Any], db: Optional[Session] = None) -> DisruptionEvent:
    """Process incoming webhook payload, update supplier products, and record a disruption event."""
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        now = datetime.now(timezone.utc)
        event_type = payload.get("event_type", "price_shock")
        supplier_id = payload.get("supplier_id")
        product_id = payload.get("product_id")
        price_change_pct = payload.get("price_change_pct", 0.0)
        new_price = payload.get("new_price")
        capacity_change_pct = payload.get("capacity_change_pct", 0.0)
        source = payload.get("source", "supplier_webhook_portal")
        severity = payload.get("severity", "high")

        supplier = None
        if supplier_id:
            supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()

        # Update supplier products if price changed
        if supplier_id and (new_price is not None or price_change_pct != 0.0):
            sp_query = db.query(SupplierProduct).filter(SupplierProduct.supplier_id == supplier_id)
            if product_id:
                sp_query = sp_query.filter(SupplierProduct.product_id == product_id)
            sps = sp_query.all()
            for sp in sps:
                if new_price is not None:
                    sp.price = float(new_price)
                elif price_change_pct != 0.0:
                    sp.price = round(sp.price * (1.0 + (price_change_pct / 100.0)), 2)

        # Create DisruptionEvent
        supp_name = supplier.name if supplier else "Unknown Supplier"
        event = DisruptionEvent(
            title=payload.get("title") or f"{event_type.replace('_', ' ').title()} Alert: {supp_name}",
            type=event_type,
            severity=severity,
            source=source,
            location_lat=supplier.lat if supplier else None,
            location_lng=supplier.lng if supplier else None,
            radius_km=50.0 if supplier else 0.0,
            raw_payload_json=payload,
            detected_at=now,
            data_provenance="real" if payload.get("is_live", False) else "simulated"
        )
        db.add(event)
        db.flush()

        # Audit Log
        supp_name = supplier.name if supplier else "Unknown Supplier"
        audit = AuditLog(
            event_id=event.id,
            actor="WEBHOOK_LISTENER",
            description=f"Received webhook {event_type} for {supp_name} ({severity}). Price delta: {price_change_pct}%.",
            timestamp=now
        )
        db.add(audit)
        db.commit()
        db.refresh(event)
        return event
    finally:
        if close_db:
            db.close()
