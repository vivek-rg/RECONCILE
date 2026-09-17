from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from app.models.policy import PolicyType, PolicyEnforcementLevel


class PolicyBaseSchema(BaseModel):
    name: str = Field(..., max_length=255)
    code: str = Field(..., max_length=50)
    policy_type: PolicyType
    enforcement_level: PolicyEnforcementLevel = PolicyEnforcementLevel.MANDATORY
    threshold_value: float
    threshold_unit: str = "PERCENT"
    is_active: bool = True
    description: str
    rule_logic_expression: str
    parameters: Dict[str, Any] = Field(default_factory=dict)


class PolicyCreateSchema(PolicyBaseSchema):
    pass


class PolicyUpdateSchema(BaseModel):
    name: Optional[str] = None
    enforcement_level: Optional[PolicyEnforcementLevel] = None
    threshold_value: Optional[float] = None
    threshold_unit: Optional[str] = None
    is_active: Optional[bool] = None
    description: Optional[str] = None
    rule_logic_expression: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None


class PolicySchema(PolicyBaseSchema):
    id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PolicyEvaluationResultSchema(BaseModel):
    policy_id: str
    policy_code: str
    policy_name: str
    policy_type: PolicyType
    enforcement_level: PolicyEnforcementLevel
    is_compliant: bool
    actual_value: float
    threshold_value: float
    threshold_unit: str
    evaluation_result_message: str
    requires_override: bool


class PolicyEvaluationSummarySchema(BaseModel):
    recommendation_id: str
    overall_status: str  # 'COMPLIANT', 'REQUIRES_APPROVAL', 'BLOCKED'
    is_auto_executable: bool
    total_policies_checked: int
    compliant_count: int
    violation_count: int
    requires_override_count: int
    evaluations: List[PolicyEvaluationResultSchema]
    evaluated_at: datetime
