"""FastAPI Router for Disruption Intelligence & Supplier Risk Monitoring.

Endpoints:
- GET /disruptions/alerts -> Filtered and paginated disruption & risk alerts
- GET /disruptions/alerts/{alert_id} -> Detailed alert record with affected POs and alternative suppliers
- POST /disruptions/alerts/{alert_id}/lifecycle -> Alert state transition (acknowledged, investigating, resolved, dismissed)
- POST /disruptions/scan -> Deterministic signal detection scanner across active suppliers and catalog items
- GET /disruptions/sources -> Telemetry and integration source configurations with health status
- POST /disruptions/sources/refresh -> Trigger safe source refresh with rate-limiting and error boundary
- POST /disruptions/alerts/{alert_id}/ai-explanation -> Grounded Groq executive briefing on alert
- POST /disruptions/export/csv -> Sanitized RFC 4180 CSV export with formula injection defense
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.api.routes_auth import get_current_user
from app.models.enterprise import EnterpriseUser, Organization
from app.services.disruption_monitoring_service import (
    scan_and_ingest_supplier_signals,
    get_disruption_alerts,
    get_alert_detail,
    update_alert_lifecycle,
    refresh_monitoring_sources,
    get_monitoring_source_configs,
    generate_alert_ai_explanation,
    export_alerts_csv,
)

router = APIRouter(prefix="/disruptions", tags=["Disruption Intelligence & Risk Monitoring"])


def get_sync_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- SCHEMAS ----------------

class AlertLifecycleUpdateRequest(BaseModel):
    new_status: str = Field(..., description="Target status: acknowledged, investigating, resolved, dismissed")
    resolution_notes: Optional[str] = Field(None, description="Resolution rationale or investigation notes")
    assigned_to: Optional[str] = Field(None, description="Assignee or team responsible")


class RefreshSourcesRequest(BaseModel):
    source_keys: Optional[List[str]] = Field(None, description="Specific source keys to refresh")


class AiExplanationRequest(BaseModel):
    alert_data: Dict[str, Any] = Field(..., description="Computed alert facts")


class ExportAlertsCsvRequest(BaseModel):
    alerts: List[Dict[str, Any]] = Field(..., description="List of alert dictionaries to export")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


# ---------------- ROUTE HANDLERS ----------------

@router.get("/alerts")
def list_alerts(
    status: Optional[str] = Query(None, description="Filter: open, acknowledged, investigating, resolved, dismissed"),
    severity: Optional[str] = Query(None, description="Filter: critical, high, medium, low"),
    alert_type: Optional[str] = Query(None, description="Filter by alert type"),
    provenance: Optional[str] = Query(None, description="Filter: verified_external, internal_signal, synthetic, simulated"),
    search: Optional[str] = Query(None, description="Search term in title, evidence, or assignee"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Retrieve filtered disruption and risk alerts for the authenticated organization."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "buyer":
        raise HTTPException(status_code=403, detail="Supplier disruption alerts are restricted to buyer organizations.")

    buyer_org_id = str(current_user.organization_id)
    return get_disruption_alerts(
        db=db,
        organization_id=buyer_org_id,
        status_filter=status,
        severity_filter=severity,
        alert_type_filter=alert_type,
        provenance_filter=provenance,
        search_query=search,
        page=page,
        page_size=page_size,
    )


@router.get("/alerts/{alert_id}")
def get_alert_by_id(
    alert_id: str,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Retrieve detailed alert record including baseline comparison, affected POs, and alternative suppliers."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "buyer":
        raise HTTPException(status_code=403, detail="Access restricted to buyer organizations.")

    buyer_org_id = str(current_user.organization_id)
    detail = get_alert_detail(db, buyer_org_id, alert_id)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found.")
    return detail


@router.post("/alerts/{alert_id}/lifecycle")
def update_lifecycle(
    alert_id: str,
    payload: AlertLifecycleUpdateRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Execute alert state transition (acknowledged, investigating, resolved, dismissed)."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "buyer":
        raise HTTPException(status_code=403, detail="Access restricted to buyer organizations.")

    buyer_org_id = str(current_user.organization_id)
    try:
        return update_alert_lifecycle(
            db=db,
            organization_id=buyer_org_id,
            alert_id=alert_id,
            new_status=payload.new_status,
            user_id=str(current_user.id),
            resolution_notes=payload.resolution_notes,
            assigned_to=payload.assigned_to,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/scan")
def trigger_signal_scan(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Trigger signal detector across active suppliers, catalog drifts, shipments, and external triggers."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "buyer":
        raise HTTPException(status_code=403, detail="Access restricted to buyer organizations.")

    buyer_org_id = str(current_user.organization_id)
    return scan_and_ingest_supplier_signals(db, buyer_org_id, auto_commit=True)


@router.get("/sources")
def get_sources(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """List telemetry and integration source configurations with health and freshness."""
    return get_monitoring_source_configs(db)


@router.post("/sources/refresh")
def refresh_sources(
    payload: RefreshSourcesRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Safely execute source refresh with rate-limiting and error boundary."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "buyer":
        raise HTTPException(status_code=403, detail="Access restricted to buyer organizations.")

    buyer_org_id = str(current_user.organization_id)
    return refresh_monitoring_sources(db, buyer_org_id, payload.source_keys)


@router.post("/alerts/{alert_id}/ai-explanation")
async def get_alert_ai_briefing(
    alert_id: str,
    payload: AiExplanationRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Generate executive AI explanation strictly grounded in computed alert metrics."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "buyer":
        raise HTTPException(status_code=403, detail="Access restricted to buyer organizations.")

    return await generate_alert_ai_explanation(payload.alert_data)


@router.post("/export/csv")
def export_csv(
    payload: ExportAlertsCsvRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Generate RFC 4180 CSV export of disruption alerts with formula injection sanitization."""
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    if not org or org.type != "buyer":
        raise HTTPException(status_code=403, detail="Access restricted to buyer organizations.")

    csv_data = export_alerts_csv(payload.alerts, payload.metadata or {})
    filename = f"reconcile_disruptions_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
