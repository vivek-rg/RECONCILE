from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.agent import (
    WorkflowExecutionRequestSchema,
    WorkflowExecutionResponseSchema,
)
from app.agents.supervisor import supervisor_orchestrator

router = APIRouter()


@router.post("/agents/orchestrate", response_model=WorkflowExecutionResponseSchema, tags=["Multi-Agent Orchestration"])
async def trigger_multi_agent_orchestration(
    request: WorkflowExecutionRequestSchema,
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger the complete 7-Agent Supply Chain Orchestration Pipeline:
    Event -> Data Agent -> Risk Agent -> Planning Agent -> Sourcing Agent -> Optimization Agent -> Reasoning Agent -> Decision.
    """
    try:
        return await supervisor_orchestrator.orchestrate(db, request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
