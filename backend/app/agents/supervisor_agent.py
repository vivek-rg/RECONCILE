"""Supervisor Agent (Agent 4/4) & Multi-Agent Pipeline Orchestrator.

Orchestration Flow:
1. Receives DisruptionEvent.
2. Invokes MonitoringAgent: Calculates VaR, blast radius, affected purchase orders.
3. Logs audit state: MONITORING_COMPLETED.
4. Invokes SourcingAgent: Common-cause risk exclusion, MCDA scoring, OR-Tools MILP solve.
5. Logs audit state: SOURCING_OPTIMIZED.
6. Invokes ReasoningAgent: Grounded explanation generation & RFQ drafting.
7. Persists final Recommendation row in PostgreSQL.
8. Logs audit state: RECOMMENDATION_GENERATED.
"""

from typing import Dict, Any, Optional
from datetime import datetime, timezone
import asyncio
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.disruption_event import DisruptionEvent
from app.models.recommendation import Recommendation
from app.models.audit_log import AuditLog
from app.agents.monitoring_agent import monitoring_agent
from app.agents.sourcing_agent import sourcing_agent
from app.agents.reasoning_agent import reasoning_agent


class SupervisorAgent:
    """Supervisor orchestrator coordinating the 4-agent decision graph."""

    def __init__(self):
        self.agent_name = "SUPERVISOR_AGENT"

    def run_pipeline(self, event_id: str, db: Optional[Session] = None) -> Recommendation:
        """Run the end-to-end 4-agent resolution pipeline for a given disruption event."""
        close_db = False
        if db is None:
            db = SessionLocal()
            close_db = True

        try:
            now = datetime.now(timezone.utc)
            event = db.query(DisruptionEvent).filter(DisruptionEvent.id == event_id).first()
            if not event:
                raise ValueError(f"DisruptionEvent '{event_id}' not found.")

            # Step 1: Supervisor dispatches to Monitoring Agent
            monitoring_output = monitoring_agent.process_event(event_id=event.id, db=db)

            audit_1 = AuditLog(
                event_id=event.id,
                actor=self.agent_name,
                description=(
                    f"Monitoring Agent quantified VaR of ${monitoring_output['value_at_risk_usd']:,.2f} "
                    f"across {monitoring_output['affected_orders_count']} open POs. "
                    f"Event priority score: {monitoring_output['priority_score']}."
                ),
                timestamp=now
            )
            db.add(audit_1)
            db.commit()

            # Step 2: Supervisor dispatches to Sourcing Agent
            sourcing_output = sourcing_agent.optimize_sourcing(
                monitoring_output=monitoring_output,
                db=db
            )

            audit_2 = AuditLog(
                event_id=event.id,
                actor=self.agent_name,
                description=(
                    f"Sourcing Agent completed OR-Tools MILP optimization (Status: {sourcing_output['status']}). "
                    f"Allocated volume across {sourcing_output.get('allocated_suppliers_count', 0)} backup suppliers. "
                    f"Expected savings: ${sourcing_output.get('expected_savings', 0.0):,.2f}."
                ),
                timestamp=datetime.now(timezone.utc)
            )
            db.add(audit_2)
            db.commit()

            # Step 3: Supervisor dispatches to Reasoning Agent
            explanation = reasoning_agent.synthesize_explanation_fallback(
                monitoring_data=monitoring_output,
                sourcing_data=sourcing_output
            )

            # Step 4: Persist Recommendation row
            rec = Recommendation(
                disruption_event_id=event.id,
                action_json={
                    "allocations": sourcing_output.get("allocations", []),
                    "is_no_action": sourcing_output.get("is_no_action", False),
                    "total_cost": sourcing_output.get("expected_cost", 0.0),
                    "baseline_cost": sourcing_output.get("baseline_cost", 0.0),
                    "expected_savings": sourcing_output.get("expected_savings", 0.0),
                    "status": sourcing_output.get("status", "optimal"),
                },
                score_breakdown_json=sourcing_output.get("score_breakdown", {}),
                expected_cost=sourcing_output.get("expected_cost", 0.0),
                expected_savings=sourcing_output.get("expected_savings", 0.0),
                explanation_text=explanation,
                status="pending_review",
                generated_at=datetime.now(timezone.utc)
            )
            db.add(rec)
            db.flush()

            audit_3 = AuditLog(
                event_id=event.id,
                recommendation_id=rec.id,
                actor=self.agent_name,
                description=f"Generated final recommendation {rec.id} (Status: pending_review).",
                timestamp=datetime.now(timezone.utc)
            )
            db.add(audit_3)
            db.commit()
            db.refresh(rec)

            return rec
        finally:
            if close_db:
                db.close()


supervisor_agent = SupervisorAgent()
