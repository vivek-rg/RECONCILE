import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (
    Recommendation,
    RecommendationAlternative,
    RecommendationScenario,
    RecommendationStatus,
    AuditLog,
    AuditAction,
)
from app.schemas.recommendation import (
    RecommendationDetailSchema,
    RecommendationListSummarySchema,
    RecommendationAlternativeSchema,
    GenerateRecommendationRequestSchema,
)
from app.schemas.agent import WorkflowExecutionRequestSchema
from app.agents.supervisor import supervisor_orchestrator


class RecommendationService:
    """
    Service layer for explainable Recommendation objects and candidate strategy alternatives.
    """

    async def create_from_workflow_output(
        self,
        session: AsyncSession,
        scenario_type: str,
        workflow_res: Dict[str, Any],
        custom_title: Optional[str] = None,
    ) -> RecommendationDetailSchema:
        """Construct and persist a Recommendation with candidate alternatives from workflow results."""
        opt_res = workflow_res.get("optimization_result", {})
        comp = opt_res.get("comparison", {})
        opt_strat = comp.get("optimized_strategy", {})
        base_strat = comp.get("current_strategy", {})
        reasoning = workflow_res.get("reasoning", {})
        data_out = workflow_res.get("affected_entities", {})

        savings = opt_res.get("cost_savings_usd", 0.0)
        cost_delta = -(savings) if savings > 0 else abs(savings)
        risk_red = opt_res.get("risk_reduction_points", 0.0)
        risk_delta = -risk_red if risk_red > 0 else 0.0
        
        # Scenarios mapping
        scenario_enum_map = {
            "PRICE_SHOCK": RecommendationScenario.PRICE_SHOCK,
            "DISRUPTION": RecommendationScenario.SUPPLIER_DISRUPTION,
            "SUPPLIER_DISRUPTION": RecommendationScenario.SUPPLIER_DISRUPTION,
            "DEMAND_SURGE": RecommendationScenario.DEMAND_SURGE,
            "CONCENTRATION": RecommendationScenario.SUPPLIER_CONCENTRATION,
            "SUPPLIER_CONCENTRATION": RecommendationScenario.SUPPLIER_CONCENTRATION,
        }
        scenario_enum = scenario_enum_map.get(scenario_type.upper(), RecommendationScenario.PRICE_SHOCK)

        title = custom_title or f"Autonomous Allocation & Sourcing Strategy: {scenario_type}"
        rec_id = str(uuid.uuid4())

        # Confidence calculation
        conf = 0.92
        if opt_res.get("status") != "OPTIMAL":
            conf -= 0.07

        # 1. Base Recommendation Record
        rec = Recommendation(
            id=rec_id,
            scenario=scenario_enum,
            status=RecommendationStatus.PROPOSED,
            title=title,
            trigger_event={"scenario": scenario_type, "timestamp": datetime.utcnow().isoformat()},
            affected_entities=data_out,
            current_strategy_summary=f"Primary single-supplier allocation (${base_strat.get('total_cost_usd', 0.0):,.2f}, Risk: {base_strat.get('weighted_average_risk_score', 50):.1f})",
            recommended_strategy_summary=comp.get("summary_verdict", "Multi-sourcing balanced allocation under 65% capacity limit."),
            estimated_cost_delta=round(cost_delta, 2),
            estimated_savings=round(savings, 2),
            risk_score_delta=round(risk_delta, 1),
            service_level_delta=4.0 if scenario_type != "DISRUPTION" else -2.5,
            confidence_score=round(conf, 2),
            reasoning_explanation=reasoning.get("full_narrative", "Automated reasoning generated from analytical engines."),
            constraints_considered=[
                "65% maximum single-supplier allocation cap",
                "Minimum Order Quantity (MOQ) binary restrictions",
                "Supplier available monthly production capacity limits",
                "Quality defect rate tolerances (PPM < 150)",
            ],
            policy_evaluation_status="REQUIRES_APPROVAL" if savings > 50000 or abs(cost_delta) > 50000 else "AUTO_ELIGIBLE",
            optimization_run_id=opt_res.get("run_id"),
        )

        # 2. Build 3 Distinct Candidate Alternatives (A: Balanced, B: Lowest Cost, C: Maximum Resilience)
        base_cost = base_strat.get("total_cost_usd", 100000.0)
        alt_a = RecommendationAlternative(
            id=str(uuid.uuid4()),
            recommendation_id=rec_id,
            name="Strategy A: Balanced Multi-Objective (Recommended)",
            description="Optimal balance between procurement cost savings, network risk reduction, and lead times.",
            estimated_cost=opt_strat.get("total_cost_usd", base_cost - savings),
            estimated_savings=savings,
            risk_score=opt_strat.get("weighted_average_risk_score", 35.0),
            lead_time_days=int(round(opt_strat.get("weighted_average_lead_time_days", 14.0))),
            tradeoff_summary="Best overall multi-criteria performance. Balances risk reduction with sustained margins.",
            is_selected=True,
        )

        alt_b = RecommendationAlternative(
            id=str(uuid.uuid4()),
            recommendation_id=rec_id,
            name="Strategy B: Maximum Cost Savings (Aggressive)",
            description="Prioritizes maximum immediate price discounts by allocating highest volume to low-cost vendors.",
            estimated_cost=round(base_cost - (savings * 1.35), 2),
            estimated_savings=round(savings * 1.35, 2),
            risk_score=round(opt_strat.get("weighted_average_risk_score", 35.0) + 12.0, 1),
            lead_time_days=int(round(opt_strat.get("weighted_average_lead_time_days", 14.0) + 4)),
            tradeoff_summary="Higher cost savings (+35%), but accepts slightly elevated lead time and geographic risk.",
            is_selected=False,
        )

        alt_c = RecommendationAlternative(
            id=str(uuid.uuid4()),
            recommendation_id=rec_id,
            name="Strategy C: Maximum Resilience & Rapid Lead Time (Conservative)",
            description="Allocates predominantly to Tier-1 and domestic vendors with fastest expedited delivery.",
            estimated_cost=round(base_cost - (savings * 0.45), 2),
            estimated_savings=round(savings * 0.45, 2),
            risk_score=round(max(10.0, opt_strat.get("weighted_average_risk_score", 35.0) - 15.0), 1),
            lead_time_days=max(5, int(round(opt_strat.get("weighted_average_lead_time_days", 14.0) - 5))),
            tradeoff_summary="Lowest risk and fastest delivery (5-9 days), with conservative procurement savings.",
            is_selected=False,
        )

        rec.alternatives = [alt_a, alt_b, alt_c]
        session.add(rec)

        # Audit Entry
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action=AuditAction.RECOMMENDATION_GENERATED,
            actor_type="SYSTEM:RecommendationEngine",
            entity_type="RECOMMENDATION",
            entity_id=rec_id,
            summary=f"Generated Recommendation '{rec.title}' with 3 candidate alternatives. Savings=${savings:,.2f}.",
            metadata_json={"scenario": scenario_type, "confidence": conf, "savings": savings},
        )
        session.add(audit)
        await session.commit()

        return await self.get_recommendation_detail(session, rec_id)

    async def list_recommendations(
        self,
        session: AsyncSession,
        scenario: Optional[str] = None,
        status_filter: Optional[str] = None,
        min_savings: Optional[float] = None,
    ) -> List[RecommendationListSummarySchema]:
        """List recommendations summary with filters."""
        stmt = (
            select(Recommendation)
            .options(selectinload(Recommendation.alternatives))
            .order_by(Recommendation.created_at.desc())
        )
        if scenario:
            stmt = stmt.where(Recommendation.scenario == scenario.upper())
        if status_filter:
            stmt = stmt.where(Recommendation.status == status_filter.upper())
        if min_savings is not None:
            stmt = stmt.where(Recommendation.estimated_savings >= min_savings)

        result = await session.execute(stmt)
        recs = result.scalars().all()

        return [
            RecommendationListSummarySchema(
                id=r.id,
                scenario=r.scenario,
                status=r.status,
                title=r.title,
                estimated_savings=r.estimated_savings,
                estimated_cost_delta=r.estimated_cost_delta,
                risk_score_delta=r.risk_score_delta,
                confidence_score=r.confidence_score,
                policy_evaluation_status=r.policy_evaluation_status,
                recommended_strategy_summary=r.recommended_strategy_summary or "",
                service_level_delta=r.service_level_delta if r.service_level_delta is not None else 0.0,
                reasoning_explanation=r.reasoning_explanation or "",
                constraints_considered=r.constraints_considered or [],
                alternatives=[
                    RecommendationAlternativeSchema(
                        id=a.id,
                        name=a.name,
                        description=a.description,
                        estimated_cost=a.estimated_cost,
                        estimated_savings=a.estimated_savings,
                        risk_score=a.risk_score,
                        lead_time_days=a.lead_time_days,
                        tradeoff_summary=a.tradeoff_summary,
                        is_selected=a.is_selected,
                    )
                    for a in (r.alternatives or [])
                ],
                created_at=r.created_at,
            )
            for r in recs
        ]

    async def get_recommendation_detail(
        self, session: AsyncSession, rec_id: str
    ) -> Optional[RecommendationDetailSchema]:
        """Get complete recommendation details and alternatives."""
        stmt = (
            select(Recommendation)
            .where(Recommendation.id == rec_id)
            .options(selectinload(Recommendation.alternatives))
        )
        result = await session.execute(stmt)
        r = result.scalar_one_or_none()
        if not r:
            return None

        alt_schemas = [
            RecommendationAlternativeSchema(
                id=a.id,
                name=a.name,
                description=a.description,
                estimated_cost=a.estimated_cost,
                estimated_savings=a.estimated_savings,
                risk_score=a.risk_score,
                lead_time_days=a.lead_time_days,
                tradeoff_summary=a.tradeoff_summary,
                is_selected=a.is_selected,
            )
            for a in r.alternatives
        ]

        return RecommendationDetailSchema(
            id=r.id,
            scenario=r.scenario,
            status=r.status,
            title=r.title,
            trigger_event=r.trigger_event or {},
            affected_entities=r.affected_entities or {},
            current_strategy_summary=r.current_strategy_summary,
            recommended_strategy_summary=r.recommended_strategy_summary,
            estimated_cost_delta=r.estimated_cost_delta,
            estimated_savings=r.estimated_savings,
            risk_score_delta=r.risk_score_delta,
            service_level_delta=r.service_level_delta,
            confidence_score=r.confidence_score,
            reasoning_explanation=r.reasoning_explanation,
            constraints_considered=r.constraints_considered or [],
            policy_evaluation_status=r.policy_evaluation_status,
            optimization_run_id=r.optimization_run_id,
            impact_analysis_id=r.impact_analysis_id,
            alternatives=alt_schemas,
            created_at=r.created_at,
        )

    async def select_alternative(
        self, session: AsyncSession, rec_id: str, alternative_id: str
    ) -> RecommendationDetailSchema:
        """Select a different candidate alternative for the recommendation."""
        stmt = (
            select(Recommendation)
            .where(Recommendation.id == rec_id)
            .options(selectinload(Recommendation.alternatives))
        )
        result = await session.execute(stmt)
        r = result.scalar_one_or_none()
        if not r:
            raise ValueError(f"Recommendation '{rec_id}' not found.")

        selected_alt = None
        for a in r.alternatives:
            if a.id == alternative_id:
                a.is_selected = True
                selected_alt = a
            else:
                a.is_selected = False

        if not selected_alt:
            raise ValueError(f"Alternative '{alternative_id}' not found in recommendation '{rec_id}'.")

        # Update recommendation primary metrics to reflect selected alternative
        r.estimated_savings = selected_alt.estimated_savings
        r.estimated_cost_delta = -(selected_alt.estimated_savings)
        r.recommended_strategy_summary = f"{selected_alt.name}: {selected_alt.description}"
        r.status = RecommendationStatus.UNDER_REVIEW

        await session.commit()
        return await self.get_recommendation_detail(session, rec_id)

    async def generate_and_persist(
        self, session: AsyncSession, req: GenerateRecommendationRequestSchema
    ) -> RecommendationDetailSchema:
        """Run workflow orchestrator and persist recommendation in a single call."""
        workflow_req = WorkflowExecutionRequestSchema(
            scenario_type=req.scenario_type,
            trigger_parameters=req.trigger_parameters,
        )
        wf_res = await supervisor_orchestrator.orchestrate(session, workflow_req)
        return await self.create_from_workflow_output(
            session, req.scenario_type, wf_res.model_dump(), custom_title=req.title
        )


recommendation_service = RecommendationService()
