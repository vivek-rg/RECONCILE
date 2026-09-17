from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from app.models.audit import AuditAction


class AuditLogSchema(BaseModel):
    id: str
    action: AuditAction
    actor_type: str
    actor_id: Optional[str] = None
    entity_type: str
    entity_id: str
    summary: str
    state_before: Optional[Dict[str, Any]] = None
    state_after: Optional[Dict[str, Any]] = None
    metadata_json: Optional[Dict[str, Any]] = None
    timestamp: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuditTimelineEventSchema(BaseModel):
    timestamp: datetime
    action: AuditAction
    actor_type: str
    actor_id: Optional[str] = None
    summary: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AuditTimelineSchema(BaseModel):
    entity_type: str
    entity_id: str
    total_events: int
    events: List[AuditTimelineEventSchema]


class OutcomeCreateSchema(BaseModel):
    recommendation_id: str
    execution_id: Optional[str] = None
    actual_savings: float = Field(..., description="Realized cost savings in USD")
    actual_risk_score: float = Field(..., ge=0, le=100, description="Realized network risk score")
    actual_service_level: float = Field(default=96.5, ge=0, le=100, description="Realized customer service level %")
    actual_otif_pct: float = Field(default=97.2, ge=0, le=100, description="On-time In-Full delivery rate %")
    cycle_time_hours: float = Field(default=2.5, ge=0, description="Decision-to-execution cycle time in hours")
    notes: Optional[str] = Field(default="Realized operational results audited post-implementation.")


class OutcomeSchema(BaseModel):
    id: str
    recommendation_id: str
    execution_id: Optional[str] = None
    predicted_savings: float
    actual_savings: float
    savings_variance: float
    predicted_risk_score: float
    actual_risk_score: float
    predicted_service_level: float
    actual_service_level: float
    actual_otif_pct: float
    cycle_time_hours: float
    realized_date: datetime
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OutcomeSummaryAnalyticsSchema(BaseModel):
    total_outcomes_tracked: int
    cumulative_predicted_savings_usd: float
    cumulative_actual_savings_usd: float
    overall_savings_realization_pct: float
    average_prediction_accuracy_pct: float
    average_actual_otif_pct: float
    average_cycle_time_hours: float
    outcomes: List[OutcomeSchema]


class FeedbackCreateSchema(BaseModel):
    recommendation_id: str
    rating: int = Field(..., ge=1, le=5, description="1 to 5 star rating of optimization recommendation quality")
    feedback_text: str = Field(..., min_length=3, description="User comments on decision quality and feasibility")
    recommended_model_adjustment: Optional[str] = Field(
        None,
        description="Suggested tuning parameter (e.g. increase safety stock factor or tighten supplier lead times)",
    )


class FeedbackSchema(BaseModel):
    id: str
    recommendation_id: str
    rating: int
    feedback_text: str
    recommended_model_adjustment: Optional[str] = None
    reviewed_by_admin: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
