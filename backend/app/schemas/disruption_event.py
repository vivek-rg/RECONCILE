"""Pydantic schemas for Disruption Events and Affected Orders."""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class AffectedOrderResponse(BaseModel):
    id: str
    disruption_event_id: str
    purchase_order_id: str
    detected_at: datetime
    impact_value: float
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class DisruptionEventBase(BaseModel):
    type: str  # 'disruption' | 'price_shock' | 'shipment_delay' | 'demand_surge'
    severity: str = "medium"
    source: str = "manual"
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    radius_km: Optional[float] = 100.0
    raw_payload_json: Optional[Dict[str, Any]] = None
    data_provenance: str = "synthetic"


class DisruptionEventCreate(DisruptionEventBase):
    pass


class DisruptionEventResponse(DisruptionEventBase):
    id: str
    detected_at: datetime
    created_at: datetime
    updated_at: datetime
    affected_orders: List[AffectedOrderResponse] = []
    model_config = ConfigDict(from_attributes=True)
