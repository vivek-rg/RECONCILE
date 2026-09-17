"""FastAPI routes for Audit Trail and Compliance History."""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, ConfigDict
from datetime import datetime

from app.db.session import get_async_db
from app.models.audit_log import AuditLog

router = APIRouter()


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


@router.get("/audit/logs", response_model=List[AuditLogResponse])
async def list_audit_logs(
    event_id: Optional[str] = Query(None, description="Filter logs by event ID"),
    recommendation_id: Optional[str] = Query(None, description="Filter logs by recommendation ID"),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve timestamped audit logs for complete governance and decision traceability."""
    query = select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit)
    if event_id:
        query = query.where(AuditLog.event_id == event_id)
    if recommendation_id:
        query = query.where(AuditLog.recommendation_id == recommendation_id)

    result = await db.execute(query)
    logs = result.scalars().all()
    return logs
