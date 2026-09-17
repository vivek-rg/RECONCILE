import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.policy import (
    Policy,
    PolicyEvaluation,
    PolicyType,
    PolicyEnforcementLevel,
)
from app.models.recommendation import Recommendation, RecommendationAlternative
from app.schemas.policy import (
    PolicyEvaluationResultSchema,
    PolicyEvaluationSummarySchema,
    PolicySchema,
    PolicyCreateSchema,
    PolicyUpdateSchema,
)


class PolicyEngine:
    """
    Enterprise Governance & Policy Enforcement Engine.
    Evaluates recommendations and allocation strategies against corporate governance rules,
    spend thresholds, single-sourcing bans, and auto-execution criteria.
    """

    async def list_policies(
        self, session: AsyncSession, active_only: bool = False
    ) -> List[PolicySchema]:
        """Fetch list of governance policies."""
        stmt = select(Policy).order_by(Policy.code)
        if active_only:
            stmt = stmt.where(Policy.is_active == True)
        result = await session.execute(stmt)
        policies = result.scalars().all()
        return [PolicySchema.model_validate(p) for p in policies]

    async def get_policy_by_id(self, session: AsyncSession, policy_id: str) -> Optional[Policy]:
        """Get single policy model."""
        stmt = select(Policy).where(Policy.id == policy_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_policy(self, session: AsyncSession, payload: PolicyCreateSchema) -> PolicySchema:
        """Create a new corporate governance policy."""
        policy = Policy(
            name=payload.name,
            code=payload.code,
            policy_type=payload.policy_type,
            enforcement_level=payload.enforcement_level,
            threshold_value=payload.threshold_value,
            threshold_unit=payload.threshold_unit,
            is_active=payload.is_active,
            description=payload.description,
            rule_logic_expression=payload.rule_logic_expression,
            parameters=payload.parameters,
        )
        session.add(policy)
        await session.commit()
        await session.refresh(policy)
        return PolicySchema.model_validate(policy)

    async def update_policy(
        self, session: AsyncSession, policy_id: str, payload: PolicyUpdateSchema
    ) -> Optional[PolicySchema]:
        """Update existing policy configuration."""
        policy = await self.get_policy_by_id(session, policy_id)
        if not policy:
            return None

        update_data = payload.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(policy, key, value)

        await session.commit()
        await session.refresh(policy)
        return PolicySchema.model_validate(policy)

    async def evaluate_recommendation(
        self, session: AsyncSession, recommendation_id: str
    ) -> PolicyEvaluationSummarySchema:
        """
        Evaluate a recommendation against all active corporate governance policies.
        Persists evaluation results and updates recommendation status.
        """
        # 1. Fetch Recommendation with Alternatives
        rec_stmt = (
            select(Recommendation)
            .where(Recommendation.id == recommendation_id)
            .options(selectinload(Recommendation.alternatives))
        )
        rec_res = await session.execute(rec_stmt)
        rec = rec_res.scalar_one_or_none()
        if not rec:
            raise ValueError(f"Recommendation with ID '{recommendation_id}' not found.")

        # 2. Fetch Active Policies
        pol_stmt = select(Policy).where(Policy.is_active == True).order_by(Policy.code)
        pol_res = await session.execute(pol_stmt)
        active_policies = pol_res.scalars().all()

        # Extract selected or primary alternative
        selected_alt = None
        if rec.alternatives:
            selected_alt = next((a for a in rec.alternatives if a.is_selected), rec.alternatives[0])

        affected_ent = rec.affected_entities or {}
        
        # 3. Clean previous evaluations
        await session.execute(
            delete(PolicyEvaluation).where(PolicyEvaluation.recommendation_id == recommendation_id)
        )

        results: List[PolicyEvaluationResultSchema] = []
        has_mandatory_violation = False
        has_warning_violation = False
        auto_eligible_check_passed = False

        for pol in active_policies:
            is_compliant = True
            requires_override = False
            actual_val = 0.0
            msg = ""

            if pol.policy_type == PolicyType.MAX_SUPPLIER_ALLOCATION:
                # E.g. max single supplier allocation limit (e.g. 65.0%)
                # Extract max allocation from affected entities or assume 65% for balanced optimizer
                alloc_pct = affected_ent.get("max_allocation_pct", 65.0)
                actual_val = float(alloc_pct)
                if actual_val > pol.threshold_value:
                    is_compliant = False
                    requires_override = (pol.enforcement_level == PolicyEnforcementLevel.MANDATORY)
                    msg = f"Allocation of {actual_val:.1f}% exceeds maximum allowable threshold of {pol.threshold_value:.1f}%."
                else:
                    msg = f"Compliant: Max allocation of {actual_val:.1f}% is within {pol.threshold_value:.1f}% ceiling."

            elif pol.policy_type == PolicyType.PROCUREMENT_VALUE_THRESHOLD:
                # Check spend value or financial delta (e.g. $150,000 threshold)
                spend_val = abs(rec.estimated_cost_delta)
                if spend_val == 0.0 and selected_alt:
                    spend_val = selected_alt.estimated_cost
                actual_val = float(spend_val)
                if actual_val > pol.threshold_value:
                    is_compliant = False
                    requires_override = True
                    msg = f"Financial commitment of ${actual_val:,.2f} exceeds threshold limit of ${pol.threshold_value:,.2f}. Managerial signoff required."
                else:
                    msg = f"Compliant: Financial commitment of ${actual_val:,.2f} is within limit of ${pol.threshold_value:,.2f}."

            elif pol.policy_type == PolicyType.MIN_SUPPLIER_DIVERSITY:
                # Ensure minimum number of active qualified suppliers (e.g. >= 2)
                sup_count = len(affected_ent.get("suppliers", [])) or 2
                actual_val = float(sup_count)
                if actual_val < pol.threshold_value:
                    is_compliant = False
                    requires_override = True
                    msg = f"Active supplier count ({int(actual_val)}) is below required diversity minimum ({int(pol.threshold_value)})."
                else:
                    msg = f"Compliant: Active supplier count ({int(actual_val)}) meets diversity minimum."

            elif pol.policy_type == PolicyType.MAX_ACCEPTABLE_RISK:
                # Check post-optimization composite risk score (e.g. <= 70.0)
                risk_sc = selected_alt.risk_score if selected_alt else 35.0
                actual_val = float(risk_sc)
                if actual_val > pol.threshold_value:
                    is_compliant = False
                    requires_override = True
                    msg = f"Strategy weighted risk score ({actual_val:.1f}) exceeds policy ceiling of {pol.threshold_value:.1f}."
                else:
                    msg = f"Compliant: Strategy risk score ({actual_val:.1f}) is well below ceiling of {pol.threshold_value:.1f}."

            elif pol.policy_type == PolicyType.AUTO_EXECUTION_ELIGIBILITY:
                # E.g. cost delta <= 25,000 USD and risk score delta <= -5.0
                cost_delta = abs(rec.estimated_cost_delta)
                risk_delta = rec.risk_score_delta
                actual_val = float(cost_delta)
                # If spend is small and risk improves, it qualifies for auto-execution
                if actual_val <= pol.threshold_value and (risk_delta <= 0.0 or rec.estimated_savings > 10000):
                    is_compliant = True
                    auto_eligible_check_passed = True
                    msg = f"Eligible for Autonomous Execution: Cost delta (${actual_val:,.2f}) <= ${pol.threshold_value:,.2f} and risk delta ({risk_delta:.1f}) favorable."
                else:
                    is_compliant = False
                    requires_override = False  # Not a violation of governance, just means human review needed
                    msg = f"Requires Human Approval: Financial scope (${actual_val:,.2f}) or operational impact exceeds autonomous execution bounds."

            elif pol.policy_type == PolicyType.SINGLE_SOURCE_PROHIBITION:
                is_single_sourced = affected_ent.get("is_single_sourced", False)
                actual_val = 1.0 if is_single_sourced else 0.0
                if is_single_sourced and pol.threshold_value == 0:
                    is_compliant = False
                    requires_override = True
                    msg = "Single-sourcing on critical category violates enterprise resilience mandate."
                else:
                    msg = "Compliant: Multi-sourcing allocation maintained."

            elif pol.policy_type == PolicyType.ESG_COMPLIANCE_MINIMUM:
                esg_sc = affected_ent.get("weighted_esg_score", 82.0)
                actual_val = float(esg_sc)
                if actual_val < pol.threshold_value:
                    is_compliant = False
                    requires_override = True
                    msg = f"ESG score ({actual_val:.1f}) falls below corporate threshold ({pol.threshold_value:.1f})."
                else:
                    msg = f"Compliant: ESG score ({actual_val:.1f}) satisfies compliance baseline."

            if not is_compliant:
                if pol.enforcement_level == PolicyEnforcementLevel.MANDATORY:
                    has_mandatory_violation = True
                elif pol.enforcement_level == PolicyEnforcementLevel.WARNING:
                    has_warning_violation = True

            # Save DB evaluation record
            eval_record = PolicyEvaluation(
                recommendation_id=recommendation_id,
                policy_id=pol.id,
                is_compliant=is_compliant,
                actual_value=actual_val,
                threshold_value=pol.threshold_value,
                evaluation_result_message=msg,
                requires_override=requires_override,
            )
            session.add(eval_record)

            results.append(
                PolicyEvaluationResultSchema(
                    policy_id=pol.id,
                    policy_code=pol.code,
                    policy_name=pol.name,
                    policy_type=pol.policy_type,
                    enforcement_level=pol.enforcement_level,
                    is_compliant=is_compliant,
                    actual_value=actual_val,
                    threshold_value=pol.threshold_value,
                    threshold_unit=pol.threshold_unit,
                    evaluation_result_message=msg,
                    requires_override=requires_override,
                )
            )

        # 4. Synthesize overall recommendation policy status
        if auto_eligible_check_passed and not has_mandatory_violation and not has_warning_violation:
            overall_status = "AUTO_ELIGIBLE"
            is_auto_exec = True
        elif has_mandatory_violation:
            overall_status = "REQUIRES_APPROVAL"
            is_auto_exec = False
        elif has_warning_violation:
            overall_status = "REQUIRES_APPROVAL"
            is_auto_exec = False
        else:
            overall_status = "COMPLIANT"
            is_auto_exec = True

        rec.policy_evaluation_status = overall_status
        await session.commit()

        return PolicyEvaluationSummarySchema(
            recommendation_id=recommendation_id,
            overall_status=overall_status,
            is_auto_executable=is_auto_exec,
            total_policies_checked=len(results),
            compliant_count=sum(1 for r in results if r.is_compliant),
            violation_count=sum(1 for r in results if not r.is_compliant),
            requires_override_count=sum(1 for r in results if r.requires_override),
            evaluations=results,
            evaluated_at=datetime.utcnow(),
        )


policy_engine = PolicyEngine()
