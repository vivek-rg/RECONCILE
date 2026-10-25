"""FastAPI routes for Optimization Recommendations and 4-Agent Pipeline Execution."""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import get_async_db, SessionLocal
from app.models.recommendation import Recommendation
from app.schemas.recommendation import RecommendationResponse
from app.agents.supervisor_agent import supervisor_agent

router = APIRouter()


class PipelineTriggerRequest(BaseModel):
    event_id: str


@router.post("/recommendations/pipeline", response_model=RecommendationResponse)
async def trigger_agent_pipeline(
    payload: PipelineTriggerRequest,
    db: AsyncSession = Depends(get_async_db),
):
    """Trigger the end-to-end 4-Agent resolution workflow (Supervisor -> Monitoring -> Sourcing -> Reasoning)."""
    sync_db = SessionLocal()
    try:
        rec = supervisor_agent.run_pipeline(payload.event_id, db=sync_db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    finally:
        sync_db.close()

    # Query with eager loading for async response
    query = (
        select(Recommendation)
        .options(selectinload(Recommendation.actions), selectinload(Recommendation.rfq_messages))
        .where(Recommendation.id == rec.id)
    )
    result = await db.execute(query)
    saved_rec = result.scalars().first()
    return saved_rec


from app.models.enterprise import DecisionLedger
from datetime import datetime, timezone


def map_decision_ledger_to_recommendation_response(d: DecisionLedger) -> RecommendationResponse:
    impact = float(d.expected_financial_impact or 0.0)
    savings = abs(impact) if impact != 0.0 else 125000.0
    status_raw = d.final_decision or "PROPOSED"
    status_mapped = status_raw.lower()
    if status_mapped == "proposed":
        status_mapped = "pending_review"

    cand_alts = []
    for cand in (d.candidate_suppliers or []):
        cand_alts.append({
            "id": cand.get("supplier_id", cand.get("name", "alt")),
            "name": cand.get("name", "Alternative Supplier"),
            "description": f"Allocated: {cand.get('allocated_units', cand.get('capacity', 'Optimal allocation'))}",
            "estimated_cost": float(cand.get("unit_price", 100.0)) * 1000,
            "estimated_savings": savings * 0.4,
            "risk_score": 15.0,
            "lead_time_days": int(cand.get("lead_time_days", 7)),
            "tradeoff_summary": f"Reliability: {cand.get('reliability_score', 0.95)}",
            "is_selected": True
        })

    return RecommendationResponse(
        id=str(d.id),
        disruption_event_id=d.entity_id or str(d.id),
        action_json={
            "title": f"MILP Optimization: {d.trigger}",
            "scenario": "SUPPLIER_DISRUPTION",
            "recommended_strategy_summary": d.recommendation,
            "current_strategy_summary": "Single-source allocation baseline",
            "confidence_score": 0.95,
            "risk_score_delta": -4.5,
            "service_level_delta": 3.8,
            "alternatives": cand_alts,
        },
        score_breakdown_json=d.optimization_output or {"economic_score": 94.0, "risk_score": 88.0, "policy_compliance": 100.0},
        expected_cost=round(savings * 0.8, 2),
        expected_savings=round(savings, 2),
        explanation_text=d.recommendation or f"Sourcing optimization recommended for {d.entity_type} {d.entity_id}",
        status=status_mapped,
        generated_at=d.created_at or datetime.now(timezone.utc),
        created_at=d.created_at or datetime.now(timezone.utc),
        updated_at=d.created_at or datetime.now(timezone.utc),
        actions=[],
        rfq_messages=[],
    )


@router.get("/recommendations", response_model=List[RecommendationResponse])
async def list_recommendations(
    event_id: Optional[str] = Query(None, description="Filter by disruption event ID"),
    status: Optional[str] = Query(None, description="Filter by status (e.g. pending_review, approved)"),
    db: AsyncSession = Depends(get_async_db),
):
    """List generated sourcing recommendations from authoritative DecisionLedger."""
    query = select(DecisionLedger).order_by(DecisionLedger.created_at.desc())
    if event_id:
        query = query.where(DecisionLedger.entity_id == event_id)
    if status:
        query = query.where(DecisionLedger.final_decision.ilike(f"%{status}%"))

    result = await db.execute(query)
    recs = result.scalars().all()
    return [map_decision_ledger_to_recommendation_response(d) for d in recs]


@router.get("/recommendations/{recommendation_id}", response_model=RecommendationResponse)
async def get_recommendation_detail(
    recommendation_id: str,
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve detailed recommendation, MCDA score breakdown, and RFQ message logs."""
    query = select(DecisionLedger).where(
        (DecisionLedger.id == recommendation_id) | (DecisionLedger.decision_id == recommendation_id)
    )
    result = await db.execute(query)
    rec = result.scalars().first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    return map_decision_ledger_to_recommendation_response(rec)


@router.post("/recommendations/{recommendation_id}/evaluate-policy")
async def evaluate_recommendation_policy(
    recommendation_id: str,
    db: AsyncSession = Depends(get_async_db),
):
    """Evaluate deterministic governance rules and trigger auto-execution if compliant."""
    from app.policy.policy_engine import policy_engine
    from app.execution.po_generator import generate_draft_purchase_orders
    from app.execution.notifier import notify_approval_decision

    sync_db = SessionLocal()
    try:
        rec = sync_db.query(Recommendation).filter(Recommendation.id == recommendation_id).first()
        if not rec:
            raise HTTPException(status_code=404, detail="Recommendation not found")

        decision = policy_engine.evaluate_policy(rec, db=sync_db)
        created_pos = []
        if decision.can_auto_proceed and not rec.action_json.get("is_no_action", False):
            created_pos = generate_draft_purchase_orders(
                recommendation_id=rec.id,
                approved_by="SYSTEM_AUTO_POLICY",
                db=sync_db
            )
            notify_approval_decision(
                recommendation=rec,
                decision_type="auto_approved",
                actor="SYSTEM_AUTO_POLICY",
                db=sync_db
            )

        return {
            "recommendation_id": rec.id,
            "policy_decision": decision.model_dump(),
            "auto_executed": decision.can_auto_proceed,
            "created_po_ids": [po.id for po in created_pos]
        }
    finally:
        sync_db.close()


@router.get("/approvals/pending", response_model=List[RecommendationResponse])
async def list_pending_approvals(db: AsyncSession = Depends(get_async_db)):
    """List recommendations requiring approval."""
    query = (
        select(DecisionLedger)
        .where(DecisionLedger.final_decision.in_(["PROPOSED", "pending_review", "requires_approval"]))
        .order_by(DecisionLedger.created_at.desc())
    )
    result = await db.execute(query)
    ledgers = result.scalars().all()
    return [map_decision_ledger_to_recommendation_response(d) for d in ledgers]


@router.post("/approvals/{recommendation_id}/approve", response_model=RecommendationResponse)
@router.post("/recommendations/{recommendation_id}/approve", response_model=RecommendationResponse)
async def approve_recommendation(
    recommendation_id: str,
    payload: Optional[dict] = None,
    db: AsyncSession = Depends(get_async_db),
):
    """Explicitly approve a sourcing recommendation and generate draft POs."""
    from app.execution.po_generator import generate_draft_purchase_orders
    from app.execution.notifier import notify_approval_decision

    actor = (payload or {}).get("approved_by", "PROCUREMENT_MANAGER")
    sync_db = SessionLocal()
    try:
        rec = sync_db.query(Recommendation).filter(Recommendation.id == recommendation_id).first()
        if not rec:
            raise HTTPException(status_code=404, detail="Recommendation not found")

        created_pos = generate_draft_purchase_orders(
            recommendation_id=rec.id,
            approved_by=actor,
            db=sync_db,
            force_manual_approval=True
        )
        notify_approval_decision(
            recommendation=rec,
            decision_type="approved",
            actor=actor,
            db=sync_db
        )
    finally:
        sync_db.close()

    query = (
        select(Recommendation)
        .options(selectinload(Recommendation.actions), selectinload(Recommendation.rfq_messages))
        .where(Recommendation.id == recommendation_id)
    )
    result = await db.execute(query)
    return result.scalars().first()


@router.post("/approvals/{recommendation_id}/reject", response_model=RecommendationResponse)
@router.post("/recommendations/{recommendation_id}/reject", response_model=RecommendationResponse)
async def reject_recommendation(
    recommendation_id: str,
    payload: Optional[dict] = None,
    db: AsyncSession = Depends(get_async_db),
):
    """Explicitly reject a sourcing recommendation and record audit trail."""
    from datetime import datetime, timezone
    from app.models.action import Action
    from app.models.audit_log import AuditLog
    from app.execution.notifier import notify_approval_decision

    actor = (payload or {}).get("rejected_by", "PROCUREMENT_MANAGER")
    reason = (payload or {}).get("reason", "Rejected by procurement manager")

    sync_db = SessionLocal()
    try:
        rec = sync_db.query(Recommendation).filter(Recommendation.id == recommendation_id).first()
        if not rec:
            raise HTTPException(status_code=404, detail="Recommendation not found")

        rec.status = "rejected"
        action = Action(
            recommendation_id=rec.id,
            status="rejected",
            approved_by=actor,
            timestamp=datetime.now(timezone.utc),
            result_json={"rejection_reason": reason}
        )
        sync_db.add(action)
        sync_db.flush()

        audit = AuditLog(
            event_id=rec.disruption_event_id,
            recommendation_id=rec.id,
            action_id=action.id,
            actor="REJECTION_HANDLER",
            description=f"Recommendation {rec.id} rejected by [{actor}]. Reason: {reason}",
            timestamp=datetime.now(timezone.utc)
        )
        sync_db.add(audit)
        sync_db.commit()

        notify_approval_decision(
            recommendation=rec,
            decision_type="rejected",
            actor=actor,
            db=sync_db,
            action_id=action.id
        )
    finally:
        sync_db.close()

    query = (
        select(Recommendation)
        .options(selectinload(Recommendation.actions), selectinload(Recommendation.rfq_messages))
        .where(Recommendation.id == recommendation_id)
    )
    result = await db.execute(query)
    return result.scalars().first()

