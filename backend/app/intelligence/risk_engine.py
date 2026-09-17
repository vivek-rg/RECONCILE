"""Deterministic multi-vector risk scoring engine.

Formulation: Pure mathematical arithmetic and rule-based evaluation.
Factors:
1. Base Disruption Severity (Low=1.0, Medium=2.0, High=3.5, Critical=5.0)
2. Supplier Concentration Risk (Percentage of open PO value concentrated with affected suppliers)
3. Geographic Co-location / Blast-Radius Exposure (Number of qualified suppliers sharing the same disruption zone)

NOTE: Zero black-box machine learning models. All scoring is 100% deterministic and explainable.
"""

from typing import Dict, Any, List, Optional
import math
from sqlalchemy.orm import Session
from app.models.supplier import Supplier
from app.models.purchase_order import PurchaseOrder
from app.models.disruption_event import DisruptionEvent


SEVERITY_WEIGHTS = {
    "low": 1.0,
    "medium": 2.0,
    "high": 3.5,
    "critical": 5.0,
}


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two points on the Earth in kilometers."""
    r = 6371.0  # Earth radius in km
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return r * c


def find_suppliers_in_radius(
    event_lat: float,
    event_lng: float,
    radius_km: float,
    suppliers: List[Supplier]
) -> List[Supplier]:
    """Find all active suppliers physically located within the disruption radius."""
    affected = []
    for s in suppliers:
        dist = haversine_distance_km(event_lat, event_lng, s.lat, s.lng)
        if dist <= radius_km:
            affected.append(s)
    return affected


def compute_compound_risk_score(
    severity: str,
    affected_suppliers_count: int,
    concentration_ratio: float,
    historic_reliability: float = 0.95,
) -> Dict[str, Any]:
    """Compute deterministic compound risk index on a 0 - 100 scale.

    Formula:
    Base = SeverityWeight (20-100)
    Concentration Multiplier = 1.0 + (1.5 * concentration_ratio)
    Co-location Exposure Multiplier = 1.0 + (0.35 * max(0, affected_suppliers_count - 1))
    Reliability Adjustment = 1.0 + (1.0 - historic_reliability)
    Compound Score = min(100.0, Base * Concentration Multiplier * Co-location Multiplier * Reliability Adjustment)
    """
    base_weight = SEVERITY_WEIGHTS.get(severity.lower(), 2.0) * 10.0  # 10 to 50

    concentration_mult = 1.0 + (1.5 * min(1.0, max(0.0, concentration_ratio)))
    colocation_mult = 1.0 + (0.35 * max(0, affected_suppliers_count - 1))
    rel_mult = 1.0 + (1.0 - max(0.0, min(1.0, historic_reliability)))

    raw_score = base_weight * concentration_mult * colocation_mult * rel_mult
    final_score = round(min(100.0, max(0.0, raw_score)), 2)

    return {
        "compound_risk_score": final_score,
        "base_severity_weight": base_weight,
        "concentration_multiplier": round(concentration_mult, 3),
        "colocation_multiplier": round(colocation_mult, 3),
        "reliability_multiplier": round(rel_mult, 3),
        "affected_suppliers_count": affected_suppliers_count,
        "concentration_ratio": round(concentration_ratio, 3),
    }


def evaluate_event_risk(event: DisruptionEvent, db: Session) -> Dict[str, Any]:
    """Evaluate full geographic and concentration risk for a database DisruptionEvent."""
    all_suppliers = db.query(Supplier).filter(Supplier.status == "active").all()

    # 1. Geographic exposure
    if event.location_lat is not None and event.location_lng is not None:
        radius = event.radius_km or 100.0
        affected_suppliers = find_suppliers_in_radius(
            event.location_lat, event.location_lng, radius, all_suppliers
        )
    else:
        # If payload specifies supplier_id directly
        supp_id = (event.raw_payload_json or {}).get("supplier_id")
        if supp_id:
            affected_suppliers = [s for s in all_suppliers if s.id == supp_id]
        else:
            affected_suppliers = all_suppliers[:1]

    affected_supplier_ids = [s.id for s in affected_suppliers]

    # 2. Supplier concentration: Calculate open PO value with affected vs total open PO value
    open_pos = db.query(PurchaseOrder).filter(
        PurchaseOrder.status.in_(["placed", "in_transit", "confirmed"])
    ).all()
    total_open_value = sum(po.total_value for po in open_pos) or 1.0
    affected_open_value = sum(
        po.total_value for po in open_pos if po.supplier_id in affected_supplier_ids
    )
    concentration_ratio = affected_open_value / total_open_value if total_open_value > 0 else 0.0

    avg_reliability = (
        sum(s.reliability_score for s in affected_suppliers) / len(affected_suppliers)
        if affected_suppliers
        else 0.95
    )

    risk_breakdown = compute_compound_risk_score(
        severity=event.severity,
        affected_suppliers_count=len(affected_suppliers),
        concentration_ratio=concentration_ratio,
        historic_reliability=avg_reliability,
    )
    risk_breakdown["affected_supplier_ids"] = affected_supplier_ids
    risk_breakdown["affected_open_po_value"] = round(affected_open_value, 2)
    risk_breakdown["total_open_po_value"] = round(total_open_value, 2)
    return risk_breakdown
