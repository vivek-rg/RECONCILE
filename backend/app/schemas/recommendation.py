"""Pydantic schemas for Recommendations and Actions."""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ActionBase(BaseModel):
    status: str = "pending"
    approved_by: str = "SYSTEM_AUTO_POLICY"
    result_json: Optional[Dict[str, Any]] = None


class ActionResponse(ActionBase):
    id: str
    recommendation_id: str
    timestamp: datetime
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class RFQMessageResponse(BaseModel):
    id: str
    recommendation_id: str
    supplier_id: str
    channel: str
    sent_at: datetime
    message_text: str
    reply_text: Optional[str] = None
    reply_parsed_json: Optional[Dict[str, Any]] = None
    reply_confidence: Optional[float] = None
    data_provenance: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


from pydantic import BaseModel, ConfigDict, model_validator


class RecommendationBase(BaseModel):
    disruption_event_id: str
    action_json: Dict[str, Any]
    score_breakdown_json: Dict[str, Any]
    expected_cost: float
    expected_savings: float
    explanation_text: str
    status: str = "pending_review"


class RecommendationCreate(RecommendationBase):
    pass


class RecommendationResponse(RecommendationBase):
    id: str
    generated_at: datetime
    created_at: datetime
    updated_at: datetime
    actions: List[ActionResponse] = []
    rfq_messages: List[RFQMessageResponse] = []

    # Frontend compatibility fields
    title: Optional[str] = None
    scenario: Optional[str] = None
    estimated_savings: Optional[float] = None
    estimated_cost_delta: Optional[float] = None
    risk_score_delta: Optional[float] = None
    service_level_delta: Optional[float] = None
    confidence_score: Optional[float] = None
    reasoning_explanation: Optional[str] = None
    current_strategy_summary: Optional[str] = None
    recommended_strategy_summary: Optional[str] = None
    trigger_event: Optional[Dict[str, Any]] = None
    affected_entities: Optional[Dict[str, Any]] = None
    constraints_considered: Optional[List[str]] = None
    policy_evaluation_status: Optional[str] = None
    alternatives: Optional[List[Dict[str, Any]]] = None

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def populate_frontend_fields(self):
        aj = self.action_json or {}
        if not self.title:
            self.title = aj.get("title", f"Allocation Recommendation {self.id[:8]}")
        if not self.scenario:
            self.scenario = aj.get("scenario", "SUPPLIER_DISRUPTION")
        if self.estimated_savings is None:
            self.estimated_savings = self.expected_savings
        if self.estimated_cost_delta is None:
            self.estimated_cost_delta = self.expected_cost
        if self.risk_score_delta is None:
            self.risk_score_delta = float(aj.get("risk_score_delta", -3.5))
        if self.service_level_delta is None:
            self.service_level_delta = float(aj.get("service_level_delta", 2.0))
        if self.confidence_score is None:
            self.confidence_score = float(aj.get("confidence_score", 0.94))
        if not self.reasoning_explanation:
            self.reasoning_explanation = self.explanation_text
        if not self.current_strategy_summary:
            self.current_strategy_summary = aj.get("current_strategy_summary", "Baseline allocation")
        if not self.recommended_strategy_summary:
            self.recommended_strategy_summary = aj.get("recommended_strategy_summary", self.explanation_text)
        if not self.trigger_event:
            self.trigger_event = aj.get("trigger_event", {"type": "SUPPLIER_DISRUPTION", "source": "Enterprise Monitor"})
        if not self.affected_entities:
            self.affected_entities = aj.get("affected_entities", {"orders_impacted": 2})
        if not self.constraints_considered:
            self.constraints_considered = aj.get("constraints_considered", ["Budget limit", "Supplier reliability", "Max lead time"])
        if not self.policy_evaluation_status:
            self.policy_evaluation_status = aj.get("policy_evaluation_status", "REQUIRES_APPROVAL" if self.status in ("pending_review", "requires_approval", "PROPOSED", "UNDER_REVIEW") else "COMPLIANT")
        if not self.alternatives:
            self.alternatives = aj.get("alternatives", [])
        return self


class ApprovalRequest(BaseModel):
    approved_by: str
    comment: Optional[str] = None


class RejectionRequest(BaseModel):
    rejected_by: str
    reason: str
