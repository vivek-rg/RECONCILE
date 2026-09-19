"""FastAPI routes for Disruption Events, Signal Feeds, Webhooks, and CSV Ingestion."""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_async_db
from app.models.disruption_event import DisruptionEvent
from app.schemas.disruption_event import DisruptionEventResponse
from app.integration.weather_client import poll_weather_signals
from app.integration.disruption_feed import ingest_disruption_feed_item, load_sample_curated_feed
from app.integration.webhook_listener import process_webhook_event
from app.integration.csv_ingest import ingest_suppliers_csv

router = APIRouter()


@router.get("/risks")
async def list_risks_for_app(
    db: AsyncSession = Depends(get_async_db),
):
    """List detected supply chain risk events formatted for frontend RiskEvent interface."""
    from datetime import datetime, timezone
    stmt = (
        select(DisruptionEvent)
        .options(selectinload(DisruptionEvent.affected_orders))
        .order_by(DisruptionEvent.detected_at.desc())
        .limit(50)
    )
    result = await db.execute(stmt)
    events = result.scalars().all()
    results = []
    for ev in events:
        results.append({
            "id": str(ev.id),
            "title": f"{ev.type.replace('_', ' ').title()} Alert ({ev.source.replace('_', ' ').title()})",
            "category": ev.type.upper(),
            "severity": ev.severity.upper(),
            "status": "DETECTED",
            "probability_score": 0.85,
            "impact_score": 0.80,
            "composite_risk_score": 82.5 if ev.severity in ("critical", "high") else 55.0,
            "description": f"Real-time telemetry detected {ev.severity} disruption from {ev.source} signal.",
            "created_at": ev.detected_at.isoformat() if ev.detected_at else datetime.now(timezone.utc).isoformat(),
        })
    return results


@router.get("/events", response_model=List[DisruptionEventResponse])
async def list_disruption_events(
    event_type: Optional[str] = Query(None, description="Filter by event type (e.g. disruption, price_shock)"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_async_db),
):
    """List detected disruption and signal events."""
    query = (
        select(DisruptionEvent)
        .options(selectinload(DisruptionEvent.affected_orders))
        .order_by(DisruptionEvent.detected_at.desc())
        .limit(limit)
    )
    if event_type:
        query = query.where(DisruptionEvent.type == event_type)
    if severity:
        query = query.where(DisruptionEvent.severity == severity)

    result = await db.execute(query)
    events = result.scalars().all()
    return events


@router.post("/events/weather-poll", response_model=List[DisruptionEventResponse])
async def trigger_weather_poll(
    supplier_id: Optional[str] = Query(None, description="Optional supplier ID to check"),
    db: AsyncSession = Depends(get_async_db),
):
    """Trigger real Open-Meteo severe weather check across active suppliers."""
    # Run poller
    events = await poll_weather_signals(force_supplier_id=supplier_id)
    if not events:
        return []
    event_ids = [e.id for e in events]
    query = select(DisruptionEvent).options(selectinload(DisruptionEvent.affected_orders)).where(DisruptionEvent.id.in_(event_ids))
    res = await db.execute(query)
    return res.scalars().all()


@router.post("/events/feed", response_model=List[DisruptionEventResponse])
async def trigger_curated_feed_ingest(db: AsyncSession = Depends(get_async_db)):
    """Load sample curated disruption feed entries tagged data_provenance='real'."""
    events = load_sample_curated_feed()
    event_ids = [e.id for e in events]
    query = select(DisruptionEvent).options(selectinload(DisruptionEvent.affected_orders)).where(DisruptionEvent.id.in_(event_ids))
    res = await db.execute(query)
    return res.scalars().all()


@router.post("/events/webhook", response_model=DisruptionEventResponse)
async def receive_webhook(payload: Dict[str, Any], db: AsyncSession = Depends(get_async_db)):
    """Receive external webhook notification for price changes, capacity updates, or delay alerts."""
    event = process_webhook_event(payload)
    query = select(DisruptionEvent).options(selectinload(DisruptionEvent.affected_orders)).where(DisruptionEvent.id == event.id)
    res = await db.execute(query)
    saved_event = res.scalars().first()
    if not saved_event:
        raise HTTPException(status_code=500, detail="Failed to save webhook event")
    return saved_event


@router.post("/ingest/csv")
async def upload_supplier_csv(
    file: UploadFile = File(...),
    provenance: str = Query("real_directory", description="Data provenance label"),
):
    """Upload CSV or Excel file containing supplier directory and product pricing information."""
    contents = await file.read()
    summary = ingest_suppliers_csv(
        file_bytes=contents,
        filename=file.filename or "upload.csv",
        default_provenance=provenance
    )
    return summary
