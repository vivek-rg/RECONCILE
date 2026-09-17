from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from app.models.execution import ExecutionActionType, ExecutionStatus


class ExecutionItemSchema(BaseModel):
    id: str
    action_type: ExecutionActionType
    target_entity_type: str
    target_entity_id: Optional[str] = None
    action_payload: Dict[str, Any]
    response_payload: Dict[str, Any]
    status: ExecutionStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExecutionSchema(BaseModel):
    id: str
    recommendation_id: str
    approval_id: Optional[str] = None
    status: ExecutionStatus
    execution_connector: str
    summary: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    items: List[ExecutionItemSchema] = Field(default_factory=list)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExecutionListSummarySchema(BaseModel):
    id: str
    recommendation_id: str
    status: ExecutionStatus
    execution_connector: str
    summary: str
    total_actions: int
    completed_actions: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ExecuteRecommendationRequestSchema(BaseModel):
    execution_connector: str = Field(
        default="Simulated Enterprise ERP Gateway (SAP / Oracle SCM)",
        description="Downstream enterprise integration target",
    )
    operator_id: str = Field(
        default="Autonomous Orchestrator / Ops Lead",
        description="Identity of execution trigger (system or user)",
    )
    auto_sync_inventory: bool = Field(
        default=True,
        description="Whether to synchronize updated safety stock into WMS records",
    )
    generate_rfqs: bool = Field(
        default=True,
        description="Whether to generate RFQ packages for secondary suppliers",
    )
