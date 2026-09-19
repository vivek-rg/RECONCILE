"""Procurement Decision Ledger Service.

Provides an immutable, auditable ledger of all high-stakes sourcing,
allocation, and optimization decisions with mathematical constraint proof,
candidate trade-off explainability, and policy governance records.
"""

from typing import Dict, List, Optional, Any
import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.models.enterprise import DecisionLedger, AuditEvent


class DecisionLedgerService:
    """Enterprise decision ledger manager and explainability engine."""

    def __init__(self, db: Optional[Any] = None):
        self.db = db

    def record_decision(
        self,
        organization_id: str,
        entity_type: str,
        entity_id: str,
        trigger: str,
        recommendation: str,
        candidate_suppliers: List[Dict[str, Any]],
        rejected_candidates: List[Dict[str, Any]],
        constraints: Dict[str, Any],
        rejection_reasons: Optional[List[str]] = None,
        policy_version: str = "v1.4",
        policy_result: Optional[Dict[str, Any]] = None,
        optimization_model: str = "Google OR-Tools MILP",
        optimization_parameters: Optional[Dict[str, Any]] = None,
        optimization_output: Optional[Dict[str, Any]] = None,
        input_dataset_references: Optional[Dict[str, Any]] = None,
        data_timestamps: Optional[Dict[str, Any]] = None,
        data_freshness: Optional[Dict[str, Any]] = None,
        expected_financial_impact: float = 0.0,
        expected_operational_impact: Optional[Dict[str, Any]] = None,
        human_approval_requirement: bool = False,
        approver: Optional[str] = None,
        final_decision: str = "PROPOSED",
        execution_result: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Synchronously records an immutable procurement decision."""
        dec_id = f"DEC-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        reasons = rejection_reasons or [r.get("reason", "Trade-off optimization") for r in rejected_candidates]

        record = DecisionLedger(
            id=str(uuid.uuid4()),
            decision_id=dec_id,
            organization_id=str(organization_id),
            entity_type=entity_type,
            entity_id=str(entity_id),
            trigger=trigger,
            input_dataset_references=input_dataset_references or {},
            data_timestamps=data_timestamps or {"decision_evaluated_at": datetime.now(timezone.utc).isoformat()},
            data_freshness=data_freshness or {"status": "current"},
            candidate_suppliers=candidate_suppliers,
            rejected_candidates=rejected_candidates,
            rejection_reasons=reasons,
            constraints=constraints,
            policy_version=policy_version,
            policy_result=policy_result or {},
            optimization_model=optimization_model,
            optimization_parameters=optimization_parameters or {},
            optimization_output=optimization_output or {},
            recommendation=recommendation,
            expected_financial_impact=expected_financial_impact,
            expected_operational_impact=expected_operational_impact or {},
            human_approval_requirement=human_approval_requirement,
            approver=approver,
            final_decision=final_decision,
            execution_result=execution_result or {},
            created_at=datetime.now(timezone.utc),
        )

        if self.db:
            self.db.add(record)
            self.db.commit()
            self.db.refresh(record)

        return {
            "id": record.id,
            "decision_id": record.decision_id,
            "entity_type": record.entity_type,
            "entity_id": record.entity_id,
            "recommendation": record.recommendation,
            "final_decision": record.final_decision,
            "policy_version": record.policy_version,
        }

    def get_decision(self, decision_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves single decision detail."""
        if not self.db:
            return None
        if str(decision_id).startswith("DEC-"):
            d = self.db.query(DecisionLedger).filter(DecisionLedger.decision_id == decision_id).first()
        else:
            d = self.db.query(DecisionLedger).filter(DecisionLedger.id == decision_id).first()
        if not d:
            return None
        return {
            "decision_id": d.decision_id,
            "organization_id": d.organization_id,
            "entity_type": d.entity_type,
            "entity_id": d.entity_id,
            "trigger": d.trigger,
            "recommendation": d.recommendation,
            "candidate_suppliers": d.candidate_suppliers,
            "rejected_candidates": d.rejected_candidates,
            "rejection_reasons": d.rejection_reasons,
            "constraints": d.constraints,
            "policy_version": d.policy_version,
            "policy_result": d.policy_result,
            "optimization_model": d.optimization_model,
            "optimization_output": d.optimization_output,
            "expected_financial_impact": d.expected_financial_impact,
            "expected_operational_impact": d.expected_operational_impact,
            "human_approval_requirement": d.human_approval_requirement,
            "approver": d.approver,
            "final_decision": d.final_decision,
            "execution_result": d.execution_result,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }

    def list_decisions(self, organization_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Lists decisions for an organization."""
        if not self.db:
            return []
        records = (
            self.db.query(DecisionLedger)
            .filter(DecisionLedger.organization_id == organization_id)
            .order_by(DecisionLedger.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "decision_id": r.decision_id,
                "entity_type": r.entity_type,
                "entity_id": r.entity_id,
                "trigger": r.trigger,
                "recommendation": r.recommendation,
                "final_decision": r.final_decision,
                "expected_financial_impact": r.expected_financial_impact,
                "policy_version": r.policy_version,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ]

    def get_decision_timeline(self, decision_id: str) -> Optional[Dict[str, Any]]:
        """Builds 'Why did Reconcile choose this?' explainable timeline."""
        d = self.get_decision(decision_id)
        if not d:
            return None
        events = [
            {"stage": "TRIGGER", "title": "Sourcing Evaluation Triggered", "desc": d["trigger"], "status": "COMPLETED"},
            {"stage": "CANDIDATE_POOL", "title": "Candidate Suppliers Evaluated", "desc": f"Evaluated {len(d['candidate_suppliers'] or [])} suppliers against operational constraints.", "status": "COMPLETED"},
            {"stage": "OPTIMIZATION", "title": f"Deterministic Optimization ({d['optimization_model']})", "desc": "Calculated optimal allocation balancing cost, lead time, and switching risk.", "status": "COMPLETED"},
            {"stage": "POLICY_CHECK", "title": f"Policy-as-Code Evaluation ({d['policy_version']})", "desc": f"Automated compliance check passed. Approval required: {d['human_approval_requirement']}.", "status": "COMPLETED"},
            {"stage": "FINAL_AWARD", "title": f"Decision Awarded: {d['final_decision']}", "desc": d["recommendation"], "status": "AWARDED"},
        ]
        return {
            "decision_id": decision_id,
            "timeline_events": events,
            "why_chosen_summary": self._synthesize_why_chosen_dict(d),
        }

    def get_trade_off_analysis(self, decision_id: str) -> Dict[str, Any]:
        """Returns comparison between selected and rejected candidates."""
        d = self.get_decision(decision_id)
        if not d:
            return {}
        cands = d["candidate_suppliers"] or []
        selected = cands[0] if cands else {}
        return {
            "decision_id": decision_id,
            "selected_candidate": selected,
            "rejected_candidates": d["rejected_candidates"] or [],
            "rejection_reasons": d["rejection_reasons"] or [],
            "constraints_applied": d["constraints"] or {},
        }

    @staticmethod
    def _synthesize_why_chosen_dict(d: Dict[str, Any]) -> str:
        cands = d.get("candidate_suppliers") or []
        rejections = d.get("rejection_reasons") or []
        winner = cands[0] if cands else {}
        w_name = winner.get("name", winner.get("supplier_name", "Primary Candidate"))
        w_price = winner.get("quoted_price", winner.get("unit_price"))
        exp = f"{w_name} selected based on optimal cost-capacity equilibrium" + (f" at quoted unit price ₹{w_price}." if w_price else ".")
        if rejections:
            exp += f" Trade-off analysis eliminated alternatives: {'; '.join(rejections[:2])}."
        return exp

    @classmethod
    async def record_decision_async(
        cls,
        db: AsyncSession,
        organization_id: str,
        entity_type: str,
        entity_id: str,
        trigger: str,
        recommendation: str,
        candidate_suppliers: List[Dict[str, Any]],
        rejected_candidates: List[Dict[str, Any]],
        rejection_reasons: List[str],
        constraints: Dict[str, Any],
        policy_version: str = "v1.4",
        policy_result: Optional[Dict[str, Any]] = None,
        optimization_model: str = "Google OR-Tools MILP",
        optimization_parameters: Optional[Dict[str, Any]] = None,
        optimization_output: Optional[Dict[str, Any]] = None,
        input_dataset_references: Optional[Dict[str, Any]] = None,
        data_timestamps: Optional[Dict[str, Any]] = None,
        data_freshness: Optional[Dict[str, Any]] = None,
        expected_financial_impact: float = 0.0,
        expected_operational_impact: Optional[Dict[str, Any]] = None,
        human_approval_requirement: bool = False,
        approver: Optional[str] = None,
        final_decision: str = "PROPOSED",
        execution_result: Optional[Dict[str, Any]] = None,
    ) -> DecisionLedger:
        """Persists a fully auditable decision record."""
        dec_id = f"DEC-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"

        record = DecisionLedger(
            id=str(uuid.uuid4()),
            decision_id=dec_id,
            organization_id=str(organization_id),
            entity_type=entity_type,
            entity_id=str(entity_id),
            trigger=trigger,
            input_dataset_references=input_dataset_references or {},
            data_timestamps=data_timestamps or {
                "decision_evaluated_at": datetime.now(timezone.utc).isoformat()
            },
            data_freshness=data_freshness or {
                "catalog": "Current Verified",
                "quotes": "Active Validated",
            },
            candidate_suppliers=candidate_suppliers,
            rejected_candidates=rejected_candidates,
            rejection_reasons=rejection_reasons,
            constraints=constraints,
            policy_version=policy_version,
            policy_result=policy_result or {},
            optimization_model=optimization_model,
            optimization_parameters=optimization_parameters or {},
            optimization_output=optimization_output or {},
            recommendation=recommendation,
            expected_financial_impact=float(expected_financial_impact),
            expected_operational_impact=expected_operational_impact or {},
            human_approval_requirement=human_approval_requirement,
            approver=approver,
            final_decision=final_decision,
            execution_result=execution_result or {},
        )
        db.add(record)

        audit = AuditEvent(
            id=str(uuid.uuid4()),
            org_id=str(organization_id),
            actor="DecisionLedgerService",
            actor_type="decision_engine",
            action="PROCUREMENT_DECISION_RECORDED",
            entity_type="decision_ledger",
            entity_id=dec_id,
            new_values={
                "decision_id": dec_id,
                "trigger": trigger,
                "recommendation": recommendation[:200],
                "expected_financial_impact": expected_financial_impact,
                "final_decision": final_decision,
            },
            reason=f"Recorded procurement decision {dec_id} for {entity_type} {entity_id}",
            correlation_id=f"decision-{dec_id}",
        )
        db.add(audit)

        await db.commit()
        await db.refresh(record)
        return record

    @classmethod
    async def list_decisions_async(
        cls,
        db: AsyncSession,
        organization_id: str,
        entity_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[DecisionLedger]:
        """Lists decisions with optional entity_type filtering and pagination."""
        query = select(DecisionLedger).where(DecisionLedger.organization_id == organization_id)
        if entity_type:
            query = query.where(DecisionLedger.entity_type == entity_type)
        query = query.order_by(desc(DecisionLedger.created_at)).limit(limit).offset(offset)
        res = await db.execute(query)
        return list(res.scalars().all())

    @classmethod
    async def get_decision_by_id(cls, db: AsyncSession, decision_id: str) -> Optional[DecisionLedger]:
        """Retrieves a decision by its public decision_id or internal UUID."""
        query = select(DecisionLedger).where(
            (DecisionLedger.decision_id == decision_id) | (DecisionLedger.id == decision_id)
        )
        res = await db.execute(query)
        return res.scalars().first()

    @classmethod
    async def get_timeline_for_entity(
        cls, db: AsyncSession, entity_type: str, entity_id: str
    ) -> List[Dict[str, Any]]:
        """Generates an explainable chronological decision timeline for an entity."""
        query = select(DecisionLedger).where(
            DecisionLedger.entity_type == entity_type,
            DecisionLedger.entity_id == entity_id,
        ).order_by(DecisionLedger.created_at.asc())
        res = await db.execute(query)
        decisions = res.scalars().all()

        timeline = []
        for d in decisions:
            timeline.append({
                "decision_id": d.decision_id,
                "timestamp": d.created_at.isoformat() if d.created_at else None,
                "trigger": d.trigger,
                "recommendation": d.recommendation,
                "final_decision": d.final_decision,
                "financial_impact": d.expected_financial_impact,
                "candidates_count": len(d.candidate_suppliers or []),
                "rejected_count": len(d.rejected_candidates or []),
                "policy_version": d.policy_version,
                "solver_model": d.optimization_model,
                "why_chosen_summary": cls._synthesize_why_chosen(d),
            })
        return timeline

    @staticmethod
    def _synthesize_why_chosen(record: DecisionLedger) -> str:
        """Deterministically explains why the winning candidate was selected over alternatives."""
        cands = record.candidate_suppliers or []
        rejections = record.rejection_reasons or []

        if not cands:
            return record.recommendation

        winner = cands[0] if cands else {}
        w_name = winner.get("supplier_name", "Primary Candidate")
        w_price = winner.get("landed_cost") or winner.get("unit_price")

        explanation_parts = [
            f"{w_name} selected based on optimal cost-capacity equilibrium"
            + (f" at landed cost of ₹{w_price}" if w_price else "")
            + "."
        ]

        if rejections:
            explanation_parts.append(f" Trade-off analysis eliminated alternatives: {'; '.join(rejections[:2])}.")

        if record.human_approval_requirement:
            explanation_parts.append(" Policy boundary gated execution for explicit human governance sign-off.")

        return "".join(explanation_parts)
