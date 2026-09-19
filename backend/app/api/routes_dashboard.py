"""FastAPI routes for Executive Dashboard metrics and KPI aggregation."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.db.session import get_async_db, get_sync_db
from app.models.supplier import Supplier
from app.models.disruption_event import DisruptionEvent, AffectedOrder
from app.models.recommendation import Recommendation
from app.schemas.audit import DashboardSummaryResponse
from app.models.enterprise import (
    EnterprisePurchaseOrder,
    SupplierProfile,
    SupplierPerformanceRecord,
    RFQ,
    Shipment,
    ApprovalRequest,
    Organization,
)
from app.api.routes_auth import get_current_user
from app.models.enterprise import EnterpriseUser

router = APIRouter()


@router.get("/dashboard/summary", response_model=DashboardSummaryResponse)
async def get_dashboard_summary(db: AsyncSession = Depends(get_async_db)):
    """Aggregate executive dashboard stats: total suppliers by provenance, VaR, savings, open disruptions, pending reviews."""
    # 1. Total suppliers & count by provenance
    supp_res = await db.execute(select(Supplier.data_provenance, func.count(Supplier.id)).group_by(Supplier.data_provenance))
    prov_counts = {row[0]: row[1] for row in supp_res.all()}
    total_suppliers = sum(prov_counts.values())

    # 2. Total Value at Risk from affected orders
    var_res = await db.execute(
        select(func.coalesce(func.sum(AffectedOrder.impact_value), 0.0))
        .where(AffectedOrder.status.in_(["identified", "mitigating"]))
    )
    total_var = float(var_res.scalar() or 0.0)

    # 3. Total potential savings from recommendations
    sav_res = await db.execute(
        select(func.coalesce(func.sum(Recommendation.expected_savings), 0.0))
    )
    total_savings = float(sav_res.scalar() or 0.0)

    # 4. Open disruptions count
    events_res = await db.execute(
        select(func.count(DisruptionEvent.id))
    )
    open_events = int(events_res.scalar() or 0)

    # 5. Pending approvals count
    pending_res = await db.execute(
        select(func.count(Recommendation.id))
        .where(Recommendation.status == "pending_review")
    )
    pending_approvals = int(pending_res.scalar() or 0)

    return DashboardSummaryResponse(
        total_suppliers=total_suppliers,
        suppliers_by_provenance=prov_counts,
        total_value_at_risk=total_var,
        total_savings_identified=total_savings,
        open_disruptions_count=open_events,
        pending_approvals_count=pending_approvals,
    )


@router.get("/dashboard/enterprise-kpis")
def get_enterprise_kpis(
    current_user: EnterpriseUser = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """
    Compute all executive dashboard KPIs from actual database records.
    Every value returned here is backed by real data — no hardcoded fallbacks.
    """
    org = db.query(Organization).filter(Organization.id == current_user.organization_id).first()
    buyer_org_id = org.id if org and org.type == "buyer" else None

    # 1. Total Spend — sum of all PO total_amounts for this buyer org
    total_spend = 0.0
    active_pos_count = 0
    if buyer_org_id:
        pos = db.query(EnterprisePurchaseOrder).filter(
            EnterprisePurchaseOrder.buyer_org_id == buyer_org_id
        ).all()
        total_spend = sum(po.total_amount for po in pos)
        active_pos_count = sum(1 for po in pos if po.status in ("approved", "in_transit", "acknowledged", "pending_approval"))

    # 2. Network Risk Score — average of all supplier overall risk scores
    suppliers = db.query(SupplierProfile).filter(SupplierProfile.status == "active").all()
    supplier_count = len(suppliers)
    if supplier_count > 0:
        # Risk is derived from (1 - reliability) * 100 as a simple composite
        avg_risk = sum((1.0 - s.reliability_score) * 100.0 for s in suppliers) / supplier_count
        network_risk_score = round(avg_risk, 1)
    else:
        network_risk_score = None  # No data

    # 3. OTIF — from actual SupplierPerformanceRecords
    perf_records = db.query(SupplierPerformanceRecord).all()
    if perf_records:
        avg_otif = sum(r.otif_rate_percent for r in perf_records) / len(perf_records)
        otif_percent = round(avg_otif, 1)
        otif_record_count = len(perf_records)
    else:
        otif_percent = None
        otif_record_count = 0

    # 4. Pending Approvals — actual approval requests in pending state
    pending_approvals = db.query(ApprovalRequest).filter(
        ApprovalRequest.status == "pending"
    ).count() if buyer_org_id else 0

    # 5. Active RFQs
    active_rfqs = 0
    if buyer_org_id:
        active_rfqs = db.query(RFQ).filter(
            RFQ.buyer_org_id == buyer_org_id,
            RFQ.status.in_(("open", "sent", "under_review", "quoted", "negotiating")),
        ).count()

    # 6. Delayed Shipments
    delayed_shipments = db.query(Shipment).filter(
        Shipment.status == "delayed"
    ).count()

    # 7. Supplier Concentration — max spend share among suppliers
    max_concentration_pct = None
    if buyer_org_id:
        supplier_spend = {}
        for po in db.query(EnterprisePurchaseOrder).filter(
            EnterprisePurchaseOrder.buyer_org_id == buyer_org_id
        ).all():
            sid = po.supplier_profile_id
            supplier_spend[sid] = supplier_spend.get(sid, 0) + po.total_amount
        if supplier_spend and total_spend > 0:
            max_concentration_pct = round(max(supplier_spend.values()) / total_spend * 100, 1)

    return {
        "status": "ok",
        "currency": "INR",
        "kpis": {
            "total_spend": total_spend,
            "total_spend_available": total_spend > 0,
            "active_purchase_orders": active_pos_count,
            "network_risk_score": network_risk_score,
            "network_risk_available": network_risk_score is not None,
            "supplier_count": supplier_count,
            "otif_percent": otif_percent,
            "otif_available": otif_percent is not None,
            "otif_record_count": otif_record_count,
            "pending_approvals": pending_approvals,
            "active_rfqs": active_rfqs,
            "delayed_shipments": delayed_shipments,
            "max_supplier_concentration_pct": max_concentration_pct,
            "concentration_available": max_concentration_pct is not None,
        },
    }
