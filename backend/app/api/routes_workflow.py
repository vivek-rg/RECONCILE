"""FastAPI API endpoints for State-Machine Procurement Workflow Engine."""

from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.services.workflow_engine import WorkflowEngine, WorkflowEngineError
from app.api.routes_auth import get_current_user_context

router = APIRouter()


class WorkflowTransitionRequest(BaseModel):
    entity_type: str = Field(..., description="'rfq' | 'quotation' | 'approval' | 'purchase_order' | 'shipment'")
    entity_id: str
    target_state: str
    reason: Optional[str] = "Standard workflow progression"
    execution_payload: Optional[Dict[str, Any]] = None


@router.post("/workflow/transition")
def execute_workflow_transition(
    payload: WorkflowTransitionRequest,
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Executes a validated state machine transition with audit history and domain event emission."""
    engine = WorkflowEngine(db)
    actor_id = user_context["user_id"]
    org_id = user_context["organization_id"]

    try:
        result = engine.transition_state(
            entity_type=payload.entity_type,
            entity_id=payload.entity_id,
            target_state=payload.target_state,
            actor_id=actor_id,
            actor_role=user_context.get("role", "buyer_procurement_lead"),
            organization_id=org_id,
            reason=payload.reason or "Standard workflow step",
            execution_payload=payload.execution_payload,
        )
        return result
    except WorkflowEngineError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow transition failure: {str(e)}")


@router.get("/workflow/history/{entity_type}/{entity_id}")
def get_workflow_history(
    entity_type: str,
    entity_id: str,
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Retrieves chronological state machine audit history for a procurement entity."""
    engine = WorkflowEngine(db)
    history = engine.get_transition_history(entity_type, entity_id)
    return {
        "entity_type": entity_type,
        "entity_id": entity_id,
        "transitions": history,
        "total_transitions": len(history),
    }
