"""FastAPI routes for Executive Dashboard metrics and KPI aggregation."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_async_db
from app.models.supplier import Supplier
from app.models.disruption_event import DisruptionEvent, AffectedOrder
from app.models.recommendation import Recommendation
from app.schemas.audit import DashboardSummaryResponse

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
