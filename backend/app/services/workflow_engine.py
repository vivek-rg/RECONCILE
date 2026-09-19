"""Procurement State Machine Workflow Engine.

Enforces strict, deterministic lifecycle transitions for RFQs, Quotations,
Purchase Orders, Shipments, and Approvals with transition validation,
immutable history logging, and domain event emission.
"""

from typing import Dict, Set, Optional, Any, Tuple, List
import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.enterprise import (
    WorkflowTransitionHistory,
    DomainEvent,
    RFQ,
    Quotation,
    EnterprisePurchaseOrder,
    Shipment,
    ApprovalRequest,
    AuditEvent,
)


class InvalidWorkflowTransitionError(ValueError):
    """Raised when an illegal state transition is attempted."""
    pass


WorkflowEngineError = InvalidWorkflowTransitionError


def _is_uuid(val: Any) -> bool:
    try:
        uuid.UUID(str(val))
        return True
    except (ValueError, AttributeError, TypeError):
        return False


class WorkflowEngine:
    """Deterministic state-machine validator and transition coordinator."""

    def __init__(self, db: Optional[Any] = None):
        self.db = db

    # Explicit allowed state machine transitions (Current State -> Allowed Target States)
    TRANSITIONS: Dict[str, Dict[str, Set[str]]] = {
        "rfq": {
            "draft": {"sent", "cancelled"},
            "sent": {"responses_received", "cancelled"},
            "responses_received": {"comparison", "negotiation", "awarded", "cancelled"},
            "comparison": {"negotiation", "awarded", "cancelled"},
            "negotiation": {"awarded", "cancelled"},
            "awarded": {"closed"},
            "cancelled": set(),
            "closed": set(),
        },
        "quotation": {
            "draft": {"submitted"},
            "submitted": {"under_review", "accepted", "rejected", "expired"},
            "under_review": {"negotiation", "accepted", "rejected", "expired"},
            "negotiation": {"accepted", "rejected", "expired"},
            "accepted": set(),
            "rejected": set(),
            "expired": set(),
        },
        "purchase_order": {
            "pending_approval": {"approved", "cancelled", "rejected"},
            "approved": {"sent", "acknowledged", "cancelled"},
            "sent": {"acknowledged", "cancelled"},
            "acknowledged": {"in_transit", "cancelled"},
            "in_transit": {"partially_delivered", "delivered", "delayed"},
            "delayed": {"in_transit", "delivered"},
            "partially_delivered": {"delivered"},
            "delivered": {"closed"},
            "cancelled": set(),
            "closed": set(),
            "rejected": set(),
        },
        "shipment": {
            "created": {"picked_up", "manifested"},
            "manifested": {"picked_up", "in_transit"},
            "picked_up": {"in_transit"},
            "in_transit": {"delayed", "customs_hold", "out_for_delivery", "delivered"},
            "delayed": {"in_transit", "out_for_delivery"},
            "customs_hold": {"in_transit", "out_for_delivery"},
            "out_for_delivery": {"delivered"},
            "delivered": set(),
        },
        "approval": {
            "pending": {"approved", "rejected", "expired"},
            "approved": set(),
            "rejected": set(),
            "expired": set(),
        },
    }

    def emit_domain_event(
        self,
        event_type: str,
        aggregate_type: str,
        aggregate_id: str,
        payload: Dict[str, Any],
        organization_id: Optional[str] = None,
    ) -> None:
        """Publishes a domain event to the domain_events table."""
        if not self.db:
            return
        
        valid_org_id = organization_id
        if not valid_org_id:
            from app.models.enterprise import Organization
            org = self.db.query(Organization).first()
            if org:
                valid_org_id = org.id
            else:
                return

        event = DomainEvent(
            id=str(uuid.uuid4()),
            event_id=f"evt-{uuid.uuid4().hex[:12]}",
            event_type=event_type,
            aggregate_type=aggregate_type,
            aggregate_id=str(aggregate_id),
            org_id=str(valid_org_id),
            payload_json=payload,
            status="published",
        )
        self.db.add(event)
        self.db.commit()

    def get_transition_history(self, entity_type: str, entity_id: str) -> List[Dict[str, Any]]:
        """Retrieves chronological transition history."""
        if not self.db:
            return []
        records = (
            self.db.query(WorkflowTransitionHistory)
            .filter(
                WorkflowTransitionHistory.entity_type == entity_type.lower().strip(),
                WorkflowTransitionHistory.entity_id == str(entity_id),
            )
            .order_by(WorkflowTransitionHistory.created_at.asc())
            .all()
        )
        return [
            {
                "id": r.id,
                "from_state": r.from_state,
                "to_state": r.to_state,
                "actor_id": r.actor_id,
                "actor_name": r.actor_name,
                "actor_role": r.actor_role,
                "reason": r.reason,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ]

    def transition_state(
        self,
        entity_type: str,
        entity_id: str,
        target_state: str,
        actor_id: Optional[str] = None,
        actor_role: str = "procurement_manager",
        organization_id: Optional[str] = None,
        reason: Optional[str] = None,
        execution_payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Synchronous state machine transition for REST endpoints and test fixtures."""
        e_type = entity_type.lower().strip()
        t_state = target_state.lower().strip()

        # Find current state from entity in database or transition history
        entity_obj = None
        current_state = None
        if self.db and _is_uuid(entity_id):
            if e_type == "rfq":
                entity_obj = self.db.query(RFQ).filter(RFQ.id == entity_id).first()
            elif e_type == "quotation":
                entity_obj = self.db.query(Quotation).filter(Quotation.id == entity_id).first()
            elif e_type in ["purchase_order", "po"]:
                e_type = "purchase_order"
                entity_obj = self.db.query(EnterprisePurchaseOrder).filter(EnterprisePurchaseOrder.id == entity_id).first()
            elif e_type == "shipment":
                entity_obj = self.db.query(Shipment).filter(Shipment.id == entity_id).first()
            elif e_type in ["approval", "approval_request"]:
                e_type = "approval"
                entity_obj = self.db.query(ApprovalRequest).filter(ApprovalRequest.id == entity_id).first()

            if entity_obj and hasattr(entity_obj, "status"):
                current_state = entity_obj.status

        if not current_state:
            history = self.get_transition_history(e_type, entity_id)
            if history:
                current_state = history[-1]["to_state"]
            else:
                current_state = "draft" if e_type in ["rfq", "quotation"] else "pending_approval" if e_type in ["purchase_order", "po"] else "created" if e_type == "shipment" else "pending"

        if not self.is_valid_transition(e_type, current_state, t_state):
            allowed = self.TRANSITIONS.get(e_type, {}).get(current_state, set())
            raise InvalidWorkflowTransitionError(
                f"Invalid workflow transition for {e_type.upper()} {entity_id}: "
                f"Cannot advance from '{current_state}' to '{t_state}'. Allowed states: {sorted(list(allowed))}."
            )

        # Mutate entity status
        if entity_obj:
            entity_obj.status = t_state
            if e_type in ["purchase_order", "po"] and t_state == "approved":
                entity_obj.approval_status = "approved"

        # Record history
        if self.db:
            history_entry = WorkflowTransitionHistory(
                id=str(uuid.uuid4()),
                entity_type=e_type,
                entity_id=str(entity_id),
                from_state=current_state,
                to_state=t_state,
                actor_id=str(actor_id) if actor_id else None,
                actor_name="Enterprise Procurement Lead",
                actor_role=actor_role,
                org_id=str(organization_id) if organization_id else None,
                reason=reason or f"Transitioned to {t_state}",
                metadata_json=execution_payload or {},
            )
            self.db.add(history_entry)
            self.db.commit()

        # Emit event
        self.emit_domain_event(
            event_type=f"{e_type.upper()}_{t_state.upper()}",
            aggregate_type=e_type,
            aggregate_id=str(entity_id),
            payload={
                "from_state": current_state,
                "to_state": t_state,
                "actor_id": actor_id,
                "reason": reason,
            },
            organization_id=organization_id,
        )

        return {
            "status": "transitioned",
            "entity_type": e_type,
            "entity_id": str(entity_id),
            "from_state": current_state,
            "to_state": t_state.upper(),
            "reason": reason,
        }

    @classmethod
    def is_valid_transition(cls, entity_type: str, current_state: str, target_state: str) -> bool:
        """Checks whether transitioning from current_state to target_state is legal."""
        curr = (current_state or "").lower().strip()
        target = (target_state or "").lower().strip()

        if curr == target:
            return True  # Idempotent no-op

        entity_rules = cls.TRANSITIONS.get(entity_type.lower())
        if not entity_rules:
            raise InvalidWorkflowTransitionError(f"Unsupported workflow entity type: '{entity_type}'")

        allowed_next = entity_rules.get(curr, set())
        return target in allowed_next

    @classmethod
    async def transition(
        cls,
        db: AsyncSession,
        entity_type: str,
        entity_id: str,
        target_state: str,
        actor_id: Optional[str] = None,
        actor_name: str = "System Workflow Engine",
        actor_role: str = "procurement_manager",
        org_id: Optional[str] = None,
        reason: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Executes a validated state machine transition, updates entity, logs history, and emits domain event."""
        e_type = entity_type.lower().strip()
        t_state = target_state.lower().strip()
        meta = metadata or {}

        # 1. Fetch current entity & current state
        current_state = None
        entity_obj = None

        if e_type == "rfq":
            entity_obj = await db.get(RFQ, entity_id)
            if not entity_obj:
                raise ValueError(f"RFQ not found with ID: {entity_id}")
            current_state = entity_obj.status
            if not org_id:
                org_id = entity_obj.buyer_org_id

        elif e_type == "quotation":
            entity_obj = await db.get(Quotation, entity_id)
            if not entity_obj:
                raise ValueError(f"Quotation not found with ID: {entity_id}")
            current_state = entity_obj.status
            if not org_id:
                org_id = entity_obj.seller_org_id

        elif e_type in ["purchase_order", "po"]:
            e_type = "purchase_order"
            entity_obj = await db.get(EnterprisePurchaseOrder, entity_id)
            if not entity_obj:
                raise ValueError(f"Purchase Order not found with ID: {entity_id}")
            current_state = entity_obj.status
            if not org_id:
                org_id = entity_obj.buyer_org_id

        elif e_type == "shipment":
            entity_obj = await db.get(Shipment, entity_id)
            if not entity_obj:
                raise ValueError(f"Shipment not found with ID: {entity_id}")
            current_state = entity_obj.status

        elif e_type in ["approval", "approval_request"]:
            e_type = "approval"
            entity_obj = await db.get(ApprovalRequest, entity_id)
            if not entity_obj:
                raise ValueError(f"Approval Request not found with ID: {entity_id}")
            current_state = entity_obj.status
            if not org_id:
                org_id = entity_obj.org_id
        else:
            raise InvalidWorkflowTransitionError(f"Unsupported entity type: '{entity_type}'")

        # 2. Validate transition
        curr = (current_state or "").lower().strip()
        if not cls.is_valid_transition(e_type, curr, t_state):
            allowed = cls.TRANSITIONS.get(e_type, {}).get(curr, set())
            raise InvalidWorkflowTransitionError(
                f"Invalid state transition for {e_type.upper()} {entity_id}: "
                f"Cannot advance from '{curr}' to '{t_state}'. Allowed target states: {sorted(list(allowed))}."
            )

        # 3. Idempotent check
        if curr == t_state:
            return {
                "status": "noop",
                "entity_type": e_type,
                "entity_id": entity_id,
                "current_state": curr,
                "message": f"{e_type.upper()} is already in state '{curr}'.",
            }

        # 4. Mutate entity state
        entity_obj.status = t_state
        if e_type in ["purchase_order", "po"] and t_state == "approved":
            entity_obj.approval_status = "approved"

        # 5. Record state transition history
        history_entry = WorkflowTransitionHistory(
            id=str(uuid.uuid4()),
            entity_type=e_type,
            entity_id=str(entity_id),
            from_state=curr,
            to_state=t_state,
            actor_id=str(actor_id) if actor_id else None,
            actor_name=actor_name,
            actor_role=actor_role,
            org_id=str(org_id) if org_id else None,
            reason=reason or f"Advancement to {t_state.upper()} via Workflow Engine",
            metadata_json=meta,
        )
        db.add(history_entry)

        # 6. Emit transactional domain event
        event_name = f"{e_type.upper()}_{t_state.upper()}"
        domain_event = DomainEvent(
            id=str(uuid.uuid4()),
            event_id=f"evt-{uuid.uuid4().hex[:12]}",
            event_type=event_name,
            aggregate_type=e_type,
            aggregate_id=str(entity_id),
            org_id=str(org_id) if org_id else "org-system",
            payload_json={
                "from_state": curr,
                "to_state": t_state,
                "actor_name": actor_name,
                "actor_role": actor_role,
                "reason": reason,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            status="published",
        )
        db.add(domain_event)

        # 7. Write immutable audit log
        audit = AuditEvent(
            id=str(uuid.uuid4()),
            org_id=str(org_id) if org_id else None,
            actor=actor_name,
            actor_type="workflow_engine",
            action=f"{e_type.upper()}_STATUS_TRANSITION",
            entity_type=e_type,
            entity_id=str(entity_id),
            old_values={"status": curr},
            new_values={"status": t_state},
            reason=reason or f"Workflow state transitioned from {curr} to {t_state}",
            correlation_id=f"wf-{entity_id}-{t_state}",
        )
        db.add(audit)

        await db.commit()

        return {
            "status": "success",
            "entity_type": e_type,
            "entity_id": str(entity_id),
            "from_state": curr,
            "to_state": t_state,
            "actor": actor_name,
            "transitioned_at": datetime.now(timezone.utc).isoformat(),
            "event_emitted": event_name,
        }
