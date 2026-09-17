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
    model_config = ConfigDict(from_attributes=True)


class ApprovalRequest(BaseModel):
    approved_by: str
    comment: Optional[str] = None


class RejectionRequest(BaseModel):
    rejected_by: str
    reason: str
