"""Monitoring Agent (Agent 1/4).

Scope:
- Wraps intelligence/risk_engine.py, impact_analysis.py, and anomaly_check.py.
- Receives a disruption event and computes blast radius, affected purchase orders, Value-at-Risk, and urgency priority.
- Purely deterministic: ZERO LLM calls, zero writes to recommendations.
"""

from typing import Dict, Any
from sqlalchemy.orm import Session

from app.intelligence.risk_engine import evaluate_event_risk
from app.intelligence.impact_analysis import analyze_disruption_impact
from app.models.disruption_event import DisruptionEvent


class MonitoringAgent:
    """Agent responsible for detecting anomalies, evaluating blast radius, and quantifying Value-at-Risk."""

    def __init__(self):
        self.agent_name = "MONITORING_AGENT"

    def process_event(self, event_id: str, db: Session) -> Dict[str, Any]:
        """Execute deterministic monitoring analysis on an incoming disruption event."""
        event = db.query(DisruptionEvent).filter(DisruptionEvent.id == event_id).first()
        if not event:
            raise ValueError(f"DisruptionEvent '{event_id}' not found.")

        # 1. Analyze impact and link affected purchase orders
        impact_data = analyze_disruption_impact(event_id, db=db, create_affected_records=True)

        # 2. Risk breakdown
        risk_data = evaluate_event_risk(event, db=db)

        return {
            "event_id": event.id,
            "event_type": event.type,
            "severity": event.severity,
            "location_lat": event.location_lat,
            "location_lng": event.location_lng,
            "radius_km": event.radius_km or 100.0,
            "affected_purchase_order_ids": impact_data["affected_purchase_order_ids"],
            "affected_orders_count": impact_data["affected_orders_count"],
            "value_at_risk_usd": impact_data["value_at_risk_usd"],
            "estimated_runway_days": impact_data["estimated_runway_days"],
            "priority_score": impact_data["priority_score"],
            "compound_risk_score": risk_data["compound_risk_score"],
            "disrupted_supplier_ids": risk_data["affected_supplier_ids"],
        }


monitoring_agent = MonitoringAgent()
