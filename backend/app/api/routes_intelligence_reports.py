"""FastAPI Router for Intelligence Reports & Decision Analytics.

Endpoints:
- GET /reports/overview -> Top-level aggregate intelligence KPIs across all domains
- POST /reports/sourcing-analysis -> Comprehensive multi-attribute sourcing comparison report
- POST /reports/negotiation-performance -> Multi-agent negotiation, round telemetry & savings report
- POST /reports/supplier-risk -> Supplier performance scorecard, OTIF trends & HHI concentration
- POST /reports/spend-analysis -> Category and supplier spend analysis with committed vs paid separation
- POST /reports/executive-summary -> Groq-grounded AI executive summary for reports
- POST /reports/export/csv -> Sanitized CSV download with spreadsheet formula injection defense
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.db.session import SessionLocal
from app.api.routes_auth import get_current_user
from app.models.enterprise import (
    EnterpriseUser,
    Organization,
    Component,
    SupplierProfile,
    NegotiationCampaign,
    Negotiation,
    EnterprisePurchaseOrder,
)
from app.services.intelligence_reports_service import (
    generate_sourcing_analysis_report,
    generate_negotiation_performance_report,
    generate_supplier_risk_report,
    generate_spend_analysis_report,
    generate_ai_executive_summary,
    export_report_csv,
)

router = APIRouter(prefix="/reports", tags=["Intelligence Reports & Decision Analytics"])


def get_sync_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- SCHEMAS ----------------

class SourcingReportRequest(BaseModel):
    component_id: Optional[str] = None
    category: Optional[str] = None
    strategy: str = "balanced"
    batch_quantity: float = 25000.0
    destination_hub: str = "Chennai Logistics Park & Sriperumbudur Hub"


class NegotiationReportRequest(BaseModel):
    date_range_days: int = 90
    status_filter: Optional[str] = "all"


class SupplierRiskReportRequest(BaseModel):
    category: Optional[str] = "all"


class SpendAnalysisReportRequest(BaseModel):
    date_range_days: int = 180
    category: Optional[str] = "all"


class AiSummaryRequest(BaseModel):
    report_type: str
    report_data: Dict[str, Any]


class CsvExportRequest(BaseModel):
    report_type: str
    report_data: Dict[str, Any]


# ---------------- ROUTES ----------------

@router.get("/overview")
def get_reports_overview(
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """High-level summary KPIs across the 4 report domains for the Intelligence Reports landing workspace."""
    buyer_org_id = str(current_user.organization_id)

    # 1. Total Sourcing Components
    total_components = db.query(Component).count()
    total_suppliers = db.query(SupplierProfile).count()

    # 2. Total Campaigns and Active Negotiations
    total_campaigns = db.query(NegotiationCampaign).filter(
        NegotiationCampaign.organization_id == buyer_org_id
    ).count()
    active_negs = db.query(Negotiation).filter(
        Negotiation.buyer_org_id == buyer_org_id,
        Negotiation.status == "active",
    ).count()
    agreed_negs = db.query(Negotiation).filter(
        Negotiation.buyer_org_id == buyer_org_id,
        Negotiation.status == "agreed",
    ).count()

    # 3. Spend Metrics
    pos = db.query(EnterprisePurchaseOrder).filter(
        EnterprisePurchaseOrder.buyer_org_id == buyer_org_id
    ).all()
    total_committed_spend = sum(float(p.total_amount) for p in pos)
    delivered_pos = [p for p in pos if p.status in ("delivered", "reconciled")]
    total_paid_spend = sum(float(p.total_amount) for p in delivered_pos)

    # 4. Average Supplier OTIF
    suppliers = db.query(SupplierProfile).all()
    avg_otif = round(
        sum(float(s.otif_rate_percent or 95.0) for s in suppliers) / max(1, len(suppliers)),
        1
    )

    return {
        "workspace": "Intelligence Reports & Decision Analytics",
        "buyer_organization_id": buyer_org_id,
        "kpis": {
            "monitored_components": total_components,
            "qualified_suppliers": total_suppliers,
            "total_campaigns": total_campaigns,
            "active_negotiations": active_negs,
            "agreed_deals": agreed_negs,
            "total_committed_spend": round(total_committed_spend, 2),
            "total_paid_spend": round(total_paid_spend, 2),
            "portfolio_average_otif": avg_otif,
            "currency": "INR",
        },
        "available_reports": [
            {
                "id": "sourcing-analysis",
                "title": "Sourcing Analysis",
                "description": "Multi-criteria ranking, landed cost breakdowns, and supplier eligibility for smartphone components.",
            },
            {
                "id": "negotiation-performance",
                "title": "Negotiation Performance",
                "description": "Multi-agent campaign outcomes, round dynamics, and verified separation of proposed, negotiated, and realized savings.",
            },
            {
                "id": "supplier-risk",
                "title": "Supplier Risk & Performance",
                "description": "Historical quarterly OTIF trends, defect rates, category HHI concentration, and certification compliance.",
            },
            {
                "id": "spend-analysis",
                "title": "Procurement Spend Analysis",
                "description": "Spend by component category and supplier, distinguishing quoted, committed PO, and paid invoice spend.",
            },
        ],
        "provenance_disclosure": "Authoritative PostgreSQL database (Supabase) single source of truth.",
    }


@router.post("/sourcing-analysis")
def get_sourcing_analysis_report(
    req: SourcingReportRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Generates a multi-attribute sourcing comparison report with MCDA score breakdowns and landed cost."""
    try:
        report = generate_sourcing_analysis_report(
            db=db,
            buyer_org_id=str(current_user.organization_id),
            component_id=req.component_id,
            category_filter=req.category,
            strategy=req.strategy,
            batch_quantity=req.batch_quantity,
            destination_hub=req.destination_hub,
        )
        return report
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Error generating sourcing analysis report: %s", e)
        raise HTTPException(status_code=500, detail="Internal error generating sourcing analysis report.")


@router.post("/negotiation-performance")
def get_negotiation_performance_report(
    req: NegotiationReportRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Generates an auditable report on multi-agent negotiation campaigns with strict savings classification."""
    try:
        report = generate_negotiation_performance_report(
            db=db,
            buyer_org_id=str(current_user.organization_id),
            date_range_days=req.date_range_days,
            status_filter=req.status_filter,
        )
        return report
    except Exception as e:
        logger.error("Error generating negotiation performance report: %s", e)
        raise HTTPException(status_code=500, detail="Internal error generating negotiation performance report.")


@router.post("/supplier-risk")
def get_supplier_risk_report(
    req: SupplierRiskReportRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Generates a supplier risk scorecard, historical quarterly OTIF trends, and category concentration (HHI)."""
    try:
        report = generate_supplier_risk_report(
            db=db,
            buyer_org_id=str(current_user.organization_id),
            category_filter=req.category,
        )
        return report
    except Exception as e:
        logger.error("Error generating supplier risk report: %s", e)
        raise HTTPException(status_code=500, detail="Internal error generating supplier risk report.")


@router.post("/spend-analysis")
def get_spend_analysis_report(
    req: SpendAnalysisReportRequest,
    db: Session = Depends(get_sync_db),
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Generates spend analytics across categories, suppliers, and periods, separating quoted, committed, and paid spend."""
    try:
        report = generate_spend_analysis_report(
            db=db,
            buyer_org_id=str(current_user.organization_id),
            date_range_days=req.date_range_days,
            category_filter=req.category,
        )
        return report
    except Exception as e:
        logger.error("Error generating spend analysis report: %s", e)
        raise HTTPException(status_code=500, detail="Internal error generating spend analysis report.")


@router.post("/executive-summary")
async def get_ai_executive_summary(
    req: AiSummaryRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Synthesizes a grounded Groq AI Executive Summary strictly referencing structured report calculations."""
    try:
        summary = await generate_ai_executive_summary(
            report_type=req.report_type,
            report_data=req.report_data,
        )
        return summary
    except Exception as e:
        logger.error("Error generating AI executive summary: %s", e)
        raise HTTPException(status_code=500, detail="Internal error generating executive summary.")


@router.post("/export/csv")
def download_report_csv(
    req: CsvExportRequest,
    current_user: EnterpriseUser = Depends(get_current_user),
):
    """Downloads sanitized CSV export of the report data with spreadsheet formula injection protection."""
    try:
        csv_content = export_report_csv(req.report_data)
        filename = f"reconcile_{req.report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        logger.error("Error exporting report CSV: %s", e)
        raise HTTPException(status_code=500, detail="Internal error exporting CSV.")
