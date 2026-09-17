from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class AgentStepOutputSchema(BaseModel):
    agent_name: str
    step_order: int
    status: str  # 'COMPLETED', 'FAILED', 'SKIPPED'
    execution_duration_ms: int
    summary: str
    output_payload: Dict[str, Any] = Field(default_factory=dict)
    key_findings: List[str] = Field(default_factory=list)


class ReasoningExplanationSchema(BaseModel):
    what_changed: str
    why_it_matters: str
    what_is_affected: str
    what_alternatives_exist: str
    what_optimization_recommends: str
    what_is_expected_impact: str
    what_constraints_considered: str
    recommended_action: str
    full_narrative: str


class WorkflowExecutionRequestSchema(BaseModel):
    scenario_type: str = Field(..., description="'PRICE_SHOCK', 'DISRUPTION', 'DEMAND_SURGE', 'CONCENTRATION'")
    trigger_parameters: Dict[str, Any] = Field(..., description="e.g. {'supplier_code': 'SUP-001', 'price_increase_pct': 15.0}")
    user_id: Optional[str] = None


class WorkflowExecutionResponseSchema(BaseModel):
    execution_id: str
    scenario_type: str
    status: str  # 'SUCCESS', 'FAILED'
    total_execution_time_ms: int
    
    # State Artifacts
    trigger_summary: str
    affected_entities: Dict[str, Any]
    risk_assessment: Dict[str, Any]
    planning_assessment: Dict[str, Any]
    sourcing_alternatives: Dict[str, Any]
    optimization_result: Dict[str, Any]
    reasoning: ReasoningExplanationSchema
    
    # Execution Trace
    agent_steps: List[AgentStepOutputSchema]
    created_at: datetime
