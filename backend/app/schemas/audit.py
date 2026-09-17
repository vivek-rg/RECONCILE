"""Pydantic schemas for AuditLog and Dashboard stats."""

from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    id: str
    event_id: Optional[str] = None
    recommendation_id: Optional[str] = None
    action_id: Optional[str] = None
    actor: str
    description: str
    timestamp: datetime
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class DashboardSummaryResponse(BaseModel):
    total_suppliers: int
    suppliers_by_provenance: Dict[str, int]
    total_value_at_risk: float
    total_savings_identified: float
    open_disruptions_count: int
    pending_approvals_count: int
