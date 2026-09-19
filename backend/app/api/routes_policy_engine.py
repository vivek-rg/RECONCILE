"""FastAPI API endpoints for Policy-as-Code Engine."""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.services.policy_as_code_engine import PolicyAsCodeEngine
from app.api.routes_auth import get_current_user_context

router = APIRouter()


class PolicySimulationRequest(BaseModel):
    policy_version: Optional[str] = "v1.4"
    context: Dict[str, Any] = Field(
        ...,
        json_schema_extra={
            "example": {
                "order_value": 2500000.0,
                "supplier_score": 0.88,
                "price_increase_pct": 14.5,
                "supplier_concentration_pct": 45.0,
                "is_new_supplier": False,
                "switching_cost": 45000.0,
            }
        }
    )


class PolicyEvaluationRequest(BaseModel):
    context: Dict[str, Any]


@router.get("/policies/definitions")
def list_policy_definitions(
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Lists active structured policy definitions and their deterministic rules."""
    engine = PolicyAsCodeEngine(db)
    return {
        "active_policies": engine.list_active_policies(organization_id=user_context["organization_id"]),
        "policy_engine_version": "v1.4",
        "evaluation_mode": "DETERMINISTIC_PRE_EXECUTION",
    }


@router.post("/policies/simulate")
def simulate_policy_execution(
    payload: PolicySimulationRequest,
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Simulates: 'Would this transaction be approved under Policy v1.4?'"""
    engine = PolicyAsCodeEngine(db)
    org_id = user_context["organization_id"]
    return engine.simulate_transaction(
        context=payload.context,
        policy_version=payload.policy_version or "v1.4",
        organization_id=org_id,
    )


@router.post("/policies/evaluate")
def evaluate_policies(
    payload: PolicyEvaluationRequest,
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Evaluates active policies against transaction context."""
    engine = PolicyAsCodeEngine(db)
    org_id = user_context["organization_id"]
    return engine.evaluate_transaction(
        context=payload.context,
        organization_id=org_id,
    )
