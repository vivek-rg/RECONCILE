from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field
from app.models.recommendation import RecommendationStatus


class PolicyOverrideSchema(BaseModel):
    policy_code: str
    justification: str = Field(..., min_length=5, description="Business rationale for policy override")


class RecommendationApprovalRequestSchema(BaseModel):
    reviewer_name: str = Field(default="Supply Chain VP / Ops Lead")
    comments: Optional[str] = Field(default="Approved pursuant to operational resilience review.")
    overrides: List[PolicyOverrideSchema] = Field(default_factory=list)


class RecommendationRejectionRequestSchema(BaseModel):
    reviewer_name: str = Field(default="Procurement Director")
    rejection_reason: str = Field(..., min_length=5, description="Explicit reason for rejecting recommendation")


class RecommendationModificationRequestSchema(BaseModel):
    reviewer_name: str = Field(default="Category Manager")
    notes: str = Field(..., min_length=5, description="Notes detailing required parameter changes")
    adjusted_parameters: Dict[str, Any] = Field(default_factory=dict)


class RecommendationApprovalResponseSchema(BaseModel):
    recommendation_id: str
    previous_status: RecommendationStatus
    new_status: RecommendationStatus
    reviewer_name: str
    action_taken: str
    audit_log_id: str
    message: str
    timestamp: datetime
