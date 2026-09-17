"""Notification Execution Module.

Dispatches internal and external stakeholder alerts on:
1. Recommendation Generation (Pending Review Alert)
2. Recommendation Policy Execution (Auto-Approval Alert)
3. Human Approval / Rejection Decision

All notifications are logged deterministically to console and PostgreSQL audit log.
"""

from typing import Dict, Any, Optional
from datetime import datetime, timezone
import logging
from sqlalchemy.orm import Session

from app.models.recommendation import Recommendation
from app.models.action import Action
from app.models.audit_log import AuditLog

logger = logging.getLogger("reconcile.notifier")


def notify_recommendation_generated(
    recommendation: Recommendation,
    db: Session
) -> Dict[str, Any]:
    """Dispatch notification when a new sourcing recommendation is ready."""
    msg = (
        f"[ALERT] New Sourcing Recommendation generated for Disruption Event '{recommendation.disruption_event_id}'. "
        f"Status: {recommendation.status}. Expected Net Savings: ${recommendation.expected_savings:,.2f}."
    )
    logger.info(msg)

    audit = AuditLog(
        event_id=recommendation.disruption_event_id,
        recommendation_id=recommendation.id,
        actor="NOTIFIER",
        description=f"Dispatched recommendation ready notification: {msg}",
        timestamp=datetime.now(timezone.utc)
    )
    db.add(audit)
    db.commit()

    return {"status": "sent", "channel": "log/stub", "message": msg}


def notify_approval_decision(
    recommendation: Recommendation,
    decision_type: str,  # 'approved' | 'rejected' | 'auto_approved'
    actor: str,
    db: Session,
    action_id: Optional[str] = None
) -> Dict[str, Any]:
    """Dispatch notification on recommendation approval or rejection."""
    msg = (
        f"[STATUS UPDATE] Sourcing Recommendation '{recommendation.id}' {decision_type.upper()} "
        f"by [{actor}]. Expected Savings: ${recommendation.expected_savings:,.2f}."
    )
    logger.info(msg)

    audit = AuditLog(
        event_id=recommendation.disruption_event_id,
        recommendation_id=recommendation.id,
        action_id=action_id,
        actor="NOTIFIER",
        description=f"Dispatched approval status notification: {msg}",
        timestamp=datetime.now(timezone.utc)
    )
    db.add(audit)
    db.commit()

    return {"status": "sent", "channel": "log/stub", "message": msg}
