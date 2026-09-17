from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from app.models.opportunity import OpportunityType, OpportunityStatus


class OpportunitySchema(BaseModel):
    id: str
    title: str
    type: OpportunityType
    status: OpportunityStatus
    estimated_annual_savings: float
    currency: str
    confidence_score: float
    implementation_effort: str  # 'LOW', 'MEDIUM', 'HIGH'
    primary_supplier_id: Optional[str] = None
    primary_supplier_code: Optional[str] = None
    target_supplier_id: Optional[str] = None
    target_supplier_code: Optional[str] = None
    product_id: Optional[str] = None
    product_sku: Optional[str] = None
    description: str
    risk_tradeoff_notes: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class OpportunityTypeBreakdownSchema(BaseModel):
    type: OpportunityType
    count: int
    total_savings: float


class OpportunitySummarySchema(BaseModel):
    total_opportunities: int
    total_projected_annual_savings_usd: float
    average_confidence_score: float
    high_confidence_opportunities_count: int
    types_breakdown: List[OpportunityTypeBreakdownSchema]
    top_opportunities: List[OpportunitySchema]


class OpportunityScanResponseSchema(BaseModel):
    status: str
    timestamp: datetime
    opportunities_found: int
    new_opportunities_created: int
    total_potential_savings_usd: float
    summary: str
