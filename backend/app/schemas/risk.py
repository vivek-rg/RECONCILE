from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from app.models.risk import RiskCategory, RiskSeverity, RiskStatus


class RiskEventSchema(BaseModel):
    id: str
    title: str
    category: RiskCategory
    severity: RiskSeverity
    status: RiskStatus
    probability_score: float
    impact_score: float
    composite_risk_score: float
    supplier_id: Optional[str] = None
    supplier_code: Optional[str] = None
    supplier_name: Optional[str] = None
    product_id: Optional[str] = None
    product_sku: Optional[str] = None
    description: str
    root_cause_explanation: Optional[str] = None
    affected_entities: Dict[str, Any] = Field(default_factory=dict)
    detected_at: datetime


class RiskCategoryBreakdownSchema(BaseModel):
    category: RiskCategory
    count: int
    average_score: float
    max_severity: RiskSeverity


class SupplyChainRiskSummarySchema(BaseModel):
    overall_network_risk_score: float  # 0 to 100
    risk_level: str                    # 'LOW', 'MODERATE', 'ELEVATED', 'CRITICAL'
    total_active_risks: int
    critical_risks_count: int
    high_risks_count: int
    suppliers_at_risk_count: int
    critical_products_exposed_count: int
    categories_breakdown: List[RiskCategoryBreakdownSchema]
    top_risks: List[RiskEventSchema]


class RiskScanResponseSchema(BaseModel):
    status: str
    timestamp: datetime
    risks_detected: int
    new_risks_created: int
    network_risk_score: float
    summary: str
