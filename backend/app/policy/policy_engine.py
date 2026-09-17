"""Policy Engine for Reconcile v3.

Enforces deterministic governance rules over recommendations:
- Zero implicit executions.
- Direct attribution to explicit policy rules.
- Complete audit logging on every rule evaluation.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.recommendation import Recommendation
from app.models.supplier import Supplier
from app.models.audit_log import AuditLog
from app.policy.policy_rules import PolicyThresholdConfig, DEFAULT_POLICY_CONFIG, PolicyDecision
from app.policy_lookup.contract_lookup import check_contract_compliance


class PolicyEngine:
    """Deterministic governance and automated approval routing engine."""

    def __init__(self, default_config: Optional[PolicyThresholdConfig] = None):
        self.config = default_config or DEFAULT_POLICY_CONFIG

    def evaluate_policy(
        self,
        recommendation: Recommendation,
        db: Session,
        custom_config: Optional[PolicyThresholdConfig] = None
    ) -> PolicyDecision:
        """Evaluate governance rules against a recommendation."""
        cfg = custom_config or self.config
        action_json = recommendation.action_json or {}
        allocations = action_json.get("allocations", [])
        is_no_action = action_json.get("is_no_action", False)
        expected_savings = recommendation.expected_savings or 0.0
        expected_cost = recommendation.expected_cost or 0.0

        if is_no_action or not allocations:
            decision = PolicyDecision(
                recommendation_id=recommendation.id,
                decision="AUTO_PROCEED",
                rule_id="POL_RULE_NO_ACTION",
                rule_description="No action required: switching cost exceeds savings or no switch recommended.",
                can_auto_proceed=True,
                requires_human_approval=False,
                contract_flags=[],
                supplier_status_flags=[],
                evaluated_thresholds=cfg.model_dump()
            )
            self._log_audit(recommendation, decision, db)
            return decision

        contract_flags: List[str] = []
        supplier_status_flags: List[str] = []

        # 1. Evaluate contract compliance and exclusivity for all allocations
        for alloc in allocations:
            supp_id = alloc.get("supplier_id")
            qty = float(alloc.get("allocated_quantity", 0.0))
            supp_name = alloc.get("supplier_name", "Supplier")

            if supp_id:
                compliance = check_contract_compliance(supplier_id=supp_id, allocated_quantity=qty, db=db)
                if not compliance["is_compliant"]:
                    for v in compliance.get("violations", []):
                        contract_flags.append(f"{supp_name}: {v}")
                elif compliance.get("has_exclusivity_flag"):
                    contract_flags.append(f"{supp_name}: Exclusivity clause review required ({compliance.get('exclusivity_terms')})")

                # 2. Check supplier partner status
                supp = db.query(Supplier).filter(Supplier.id == supp_id).first()
                if supp and supp.data_provenance not in ["real_pilot", "synthetic"]:
                    supplier_status_flags.append(f"{supp_name}: New or unvetted directory supplier")

        # 3. Rule evaluation hierarchy
        if cfg.require_zero_contract_flags and contract_flags:
            decision = PolicyDecision(
                recommendation_id=recommendation.id,
                decision="REQUIRES_HUMAN_APPROVAL",
                rule_id="POL_RULE_CONTRACT_FLAG",
                rule_description=f"Blocked pending human review: {len(contract_flags)} contract/exclusivity flag(s) detected.",
                can_auto_proceed=False,
                requires_human_approval=True,
                contract_flags=contract_flags,
                supplier_status_flags=supplier_status_flags,
                evaluated_thresholds=cfg.model_dump()
            )
        elif cfg.require_existing_partner and supplier_status_flags:
            decision = PolicyDecision(
                recommendation_id=recommendation.id,
                decision="REQUIRES_HUMAN_APPROVAL",
                rule_id="POL_RULE_NEW_SUPPLIER",
                rule_description=f"Blocked pending human review: unvetted backup supplier(s) involved.",
                can_auto_proceed=False,
                requires_human_approval=True,
                contract_flags=contract_flags,
                supplier_status_flags=supplier_status_flags,
                evaluated_thresholds=cfg.model_dump()
            )
        elif expected_savings > cfg.max_auto_approved_savings:
            decision = PolicyDecision(
                recommendation_id=recommendation.id,
                decision="REQUIRES_HUMAN_APPROVAL",
                rule_id="POL_RULE_HIGH_SAVINGS_VALUE",
                rule_description=(
                    f"High value impact: Projected savings (${expected_savings:,.2f}) "
                    f"exceeds auto-approval limit (${cfg.max_auto_approved_savings:,.2f})."
                ),
                can_auto_proceed=False,
                requires_human_approval=True,
                contract_flags=contract_flags,
                supplier_status_flags=supplier_status_flags,
                evaluated_thresholds=cfg.model_dump()
            )
        elif expected_cost > cfg.max_auto_po_value:
            decision = PolicyDecision(
                recommendation_id=recommendation.id,
                decision="REQUIRES_HUMAN_APPROVAL",
                rule_id="POL_RULE_HIGH_PO_VALUE",
                rule_description=(
                    f"High PO value: Total commitment (${expected_cost:,.2f}) "
                    f"exceeds auto-approval cap (${cfg.max_auto_po_value:,.2f})."
                ),
                can_auto_proceed=False,
                requires_human_approval=True,
                contract_flags=contract_flags,
                supplier_status_flags=supplier_status_flags,
                evaluated_thresholds=cfg.model_dump()
            )
        else:
            # Low-risk, vetted supplier, contract-compliant, savings within threshold
            decision = PolicyDecision(
                recommendation_id=recommendation.id,
                decision="AUTO_PROCEED",
                rule_id="POL_RULE_AUTO_PROCEED_LOW_RISK",
                rule_description=(
                    f"Auto-proceed approved: Known supplier, fully contract-compliant, "
                    f"savings ${expected_savings:,.2f} within threshold."
                ),
                can_auto_proceed=True,
                requires_human_approval=False,
                contract_flags=contract_flags,
                supplier_status_flags=supplier_status_flags,
                evaluated_thresholds=cfg.model_dump()
            )

        self._log_audit(recommendation, decision, db)
        return decision

    def _log_audit(self, recommendation: Recommendation, decision: PolicyDecision, db: Session) -> None:
        """Write timestamped audit log entry for the policy evaluation."""
        audit = AuditLog(
            event_id=recommendation.disruption_event_id,
            recommendation_id=recommendation.id,
            actor="POLICY_ENGINE",
            description=(
                f"Policy Rule [{decision.rule_id}] fired. Decision: {decision.decision}. "
                f"{decision.rule_description}"
            ),
            timestamp=datetime.now(timezone.utc)
        )
        db.add(audit)
        db.commit()


policy_engine = PolicyEngine()
