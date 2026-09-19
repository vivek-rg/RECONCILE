"""FastAPI API endpoints for Enterprise Data Quality Engine."""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_sync_db
from app.services.data_quality_engine import DataQualityEngine
from app.api.routes_auth import get_current_user_context

router = APIRouter()


@router.post("/data-quality/audit")
def run_data_quality_audit(
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Executes a full deterministic data quality audit across suppliers, catalog, quotes, inventory, and POs."""
    engine = DataQualityEngine(db)
    org_id = user_context["organization_id"]
    return engine.audit_organization_data(organization_id=org_id, persist_issues=True)


@router.get("/data-quality/summary")
def get_data_quality_summary(
    db: Session = Depends(get_sync_db),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
):
    """Retrieves current data quality health summary without forcing re-audit."""
    engine = DataQualityEngine(db)
    org_id = user_context["organization_id"]
    return engine.audit_organization_data(organization_id=org_id, persist_issues=False)
