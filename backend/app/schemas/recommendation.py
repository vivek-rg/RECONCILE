from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from app.models.recommendation import (
    RecommendationScenario,
    RecommendationStatus,
)


class RecommendationAlternativeSchema(BaseModel):
    id: str
    name: str
    description: str
    estimated_cost: float
    estimated_savings: float
    risk_score: float
    lead_time_days: int
    tradeoff_summary: str
    is_selected: bool


class RecommendationListSummarySchema(BaseModel):
    id: str
    scenario: RecommendationScenario
    status: RecommendationStatus
    title: str
    estimated_savings: float
    estimated_cost_delta: float
    risk_score_delta: float
    confidence_score: float
    policy_evaluation_status: str
    recommended_strategy_summary: Optional[str] = ""
    service_level_delta: Optional[float] = 0.0
    reasoning_explanation: Optional[str] = ""
    constraints_considered: Optional[List[str]] = []
    alternatives: Optional[List[RecommendationAlternativeSchema]] = []
    created_at: datetime


class RecommendationDetailSchema(BaseModel):
    id: str
    scenario: RecommendationScenario
    status: RecommendationStatus
    title: str
    
    # Trigger & Scope
    trigger_event: Dict[str, Any]
    affected_entities: Dict[str, Any]
    
    # Strategy Comparison
    current_strategy_summary: str
    recommended_strategy_summary: str
    
    # Financial & Operational Metrics
    estimated_cost_delta: float
    estimated_savings: float
    risk_score_delta: float
    service_level_delta: float
    confidence_score: float
    
    # 8-Point Grounded Reasoning
    reasoning_explanation: str
    constraints_considered: List[str]
    
    # Governance & Status
    policy_evaluation_status: str
    optimization_run_id: Optional[str] = None
    impact_analysis_id: Optional[str] = None
    
    # Alternatives
    alternatives: List[RecommendationAlternativeSchema]
    created_at: datetime


class SelectAlternativeRequestSchema(BaseModel):
    alternative_id: str
    user_notes: Optional[str] = None


class GenerateRecommendationRequestSchema(BaseModel):
    scenario_type: str = Field(..., description="'PRICE_SHOCK', 'DISRUPTION', 'DEMAND_SURGE', 'CONCENTRATION'")
    trigger_parameters: Dict[str, Any]
    title: Optional[str] = None
