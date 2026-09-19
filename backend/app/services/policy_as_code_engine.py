"""Policy-as-Code Engine.

Evaluates structured, versioned governance policies against procurement
transactions (PO value, supplier reliability, price variance, single-source
concentration, switching costs) and supports pre-execution simulation.
"""

from typing import Dict, List, Optional, Any, Tuple
import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.enterprise import PolicyDefinition, AuditEvent


class PolicyEvaluationResult:
    """Structured result of policy evaluation."""
    def __init__(
        self,
        can_auto_proceed: bool,
        requires_human_approval: bool,
        is_blocked: bool,
        triggered_rules: List[Dict[str, Any]],
        governance_tier: str,
        policy_version: str,
        summary: str,
    ):
        self.can_auto_proceed = can_auto_proceed
        self.requires_human_approval = requires_human_approval
        self.is_blocked = is_blocked
        self.triggered_rules = triggered_rules
        self.governance_tier = governance_tier  # 'AUTONOMOUS' | 'REQUIRES APPROVAL' | 'BLOCKED'
        self.policy_version = policy_version
        self.summary = summary

    def to_dict(self) -> Dict[str, Any]:
        return {
            "can_auto_proceed": self.can_auto_proceed,
            "requires_human_approval": self.requires_human_approval,
            "is_blocked": self.is_blocked,
            "governance_tier": self.governance_tier,
            "policy_version": self.policy_version,
            "triggered_rules": self.triggered_rules,
            "summary": self.summary,
        }


class PolicyAsCodeEngine:
    """Deterministic policy-as-code evaluator and simulator."""

    def __init__(self, db: Optional[Any] = None):
        self.db = db

    DEFAULT_POLICIES = [
        {
            "policy_id": "POL_MAX_PO_VALUE",
            "version": "v1.4",
            "name": "High-Value Purchase Order Governance",
            "description": "Purchase orders exceeding ₹1,000,000 require Executive/VP Procurement approval.",
            "conditions_json": [{"field": "order_value", "operator": "gt", "value": 1000000.0}],
            "actions_json": [{"action": "require_approval", "role": "vp_procurement", "type": "REQUIRE_EXECUTIVE_APPROVAL"}],
            "severity": "requires_approval",
        },
        {
            "policy_id": "POL_PRICE_INCREASE_GATING",
            "version": "v1.4",
            "name": "Price Shock Negotiation Gating",
            "description": "Price increase exceeding 10% requires mandatory renegotiation before award.",
            "conditions_json": [{"field": "price_increase_pct", "operator": "gt", "value": 10.0}],
            "actions_json": [{"action": "require_negotiation", "type": "REQUIRE_NEGOTIATION"}],
            "severity": "requires_approval",
        },
        {
            "policy_id": "POL_CONCENTRATION_LIMIT",
            "version": "v1.4",
            "name": "Single-Source Concentration Cap",
            "description": "Component spend exceeding 40% with a single vendor triggers diversification review.",
            "conditions_json": [{"field": "supplier_concentration_pct", "operator": "gt", "value": 40.0}],
            "actions_json": [{"action": "warn_concentration", "type": "CONCENTRATION_WARNING"}],
            "severity": "requires_approval",
        },
        {
            "policy_id": "POL_MIN_SUPPLIER_SCORE",
            "version": "v1.4",
            "name": "Reliability Threshold Floor",
            "description": "Suppliers with reliability score below 0.70 cannot be awarded primary allocation.",
            "conditions_json": [{"field": "supplier_score", "operator": "lt", "value": 0.70}],
            "actions_json": [{"action": "block_allocation", "type": "BLOCK_PRIMARY_SELECTION"}],
            "severity": "blocked",
        },
        {
            "policy_id": "POL_UNVETTED_SUPPLIER",
            "version": "v1.4",
            "name": "New Vendor Qualification Gate",
            "description": "Suppliers without approved onboarding status require human sign-off.",
            "conditions_json": [{"field": "is_new_supplier", "operator": "eq", "value": True}],
            "actions_json": [{"action": "require_qualification", "type": "QUALIFICATION_REQUIRED"}],
            "severity": "requires_approval",
        },
        {
            "policy_id": "POL_SWITCHING_COST_GATE",
            "version": "v1.4",
            "name": "High Switching Cost Gate",
            "description": "Switching costs exceeding ₹50,000 require additional director sign-off.",
            "conditions_json": [{"field": "switching_cost", "operator": "gt", "value": 50000.0}],
            "actions_json": [{"action": "require_approval", "type": "REQUIRE_SWITCHING_APPROVAL"}],
            "severity": "requires_approval",
        },
    ]

    def list_active_policies(self, organization_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lists active policy definitions."""
        return self.DEFAULT_POLICIES

    def evaluate_transaction(self, context: Dict[str, Any], organization_id: Optional[str] = None) -> Dict[str, Any]:
        """Synchronously evaluates transaction context against deterministic policy rules."""
        # Normalize fields
        val_map = {
            "order_value": context.get("order_value", context.get("total_order_value", 0.0)),
            "supplier_score": context.get("supplier_score", context.get("reliability_score", 1.0)),
            "price_increase_pct": context.get("price_increase_pct", context.get("price_increase_percent", 0.0)),
            "supplier_concentration_pct": context.get("supplier_concentration_pct", context.get("spend_concentration_percent", 0.0)),
            "is_new_supplier": context.get("is_new_supplier", not context.get("is_vetted_partner", True)),
            "switching_cost": context.get("switching_cost", 0.0),
        }

        triggered_actions = []
        is_blocked = False
        requires_human_approval = False

        for pol in self.DEFAULT_POLICIES:
            for cond in pol["conditions_json"]:
                fld = cond["field"]
                op = cond["operator"]
                target = cond["value"]
                actual = val_map.get(fld)

                matched = False
                if op == "gt" and actual is not None and actual > target:
                    matched = True
                elif op == "lt" and actual is not None and actual < target:
                    matched = True
                elif op == "eq" and actual == target:
                    matched = True

                if matched:
                    for act in pol["actions_json"]:
                        triggered_actions.append(act)
                        if pol["severity"] == "blocked":
                            is_blocked = True
                        elif pol["severity"] == "requires_approval":
                            requires_human_approval = True

        is_approved = not is_blocked

        return {
            "is_approved": is_approved,
            "requires_human_approval": requires_human_approval,
            "is_blocked": is_blocked,
            "policy_version": "v1.4",
            "triggered_actions": triggered_actions,
            "rules_evaluated": len(self.DEFAULT_POLICIES),
            "status": "BLOCKED" if is_blocked else "REQUIRES_APPROVAL" if requires_human_approval else "AUTONOMOUS",
        }

    def simulate_transaction(
        self, context: Dict[str, Any], policy_version: str = "v1.4", organization_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Simulates: 'Would this transaction be approved under Policy v1.4?'"""
        eval_res = self.evaluate_transaction(context, organization_id)
        status = "APPROVED"
        if eval_res["is_blocked"]:
            status = "BLOCKED"
        elif eval_res["requires_human_approval"]:
            status = "REQUIRES_EXECUTIVE_APPROVAL"

        return {
            "simulation_status": status,
            "policy_version": policy_version,
            "is_approved": eval_res["is_approved"],
            "requires_human_approval": eval_res["requires_human_approval"],
            "triggered_actions": eval_res["triggered_actions"],
            "tested_context": context,
            "simulation_note": "Deterministic Policy-as-Code Simulation (Pre-Execution Validation)",
        }

    @classmethod
    async def evaluate_context(
        cls,
        db: AsyncSession,
        org_id: str,
        context: Dict[str, Any],
        target_version: Optional[str] = "v1.4",
    ) -> PolicyEvaluationResult:
        """Evaluates procurement transaction context against active policies."""
        # Query active policies for this organization (fallback to default policies if none stored)
        query = select(PolicyDefinition).where(
            PolicyDefinition.organization_id == org_id,
            PolicyDefinition.status == "active",
        )
        if target_version:
            query = query.where(PolicyDefinition.version == target_version)

        res = await db.execute(query)
        stored_policies = res.scalars().all()

        rules_to_evaluate = []
        if stored_policies:
            for sp in stored_policies:
                rules_to_evaluate.append({
                    "policy_id": sp.policy_id,
                    "version": sp.version,
                    "name": sp.name,
                    "conditions": sp.conditions_json,
                    "actions": sp.actions_json,
                    "severity": sp.severity,
                })
        else:
            rules_to_evaluate = [
                {
                    "policy_id": p["policy_id"],
                    "version": p["version"],
                    "name": p["name"],
                    "conditions": p["conditions_json"],
                    "actions": p["actions_json"],
                    "severity": p["severity"],
                }
                for p in cls.DEFAULT_POLICIES
            ]

        triggered = []
        has_blocking = False
        has_approval = False

        for rule in rules_to_evaluate:
            rule_matched = False
            for cond in rule["conditions"]:
                field = cond.get("field")
                op = cond.get("operator")
                target_val = cond.get("value")
                actual_val = context.get(field)

                if actual_val is None:
                    continue

                if op == "gt" and actual_val > target_val:
                    rule_matched = True
                elif op == "lt" and actual_val < target_val:
                    rule_matched = True
                elif op == "gte" and actual_val >= target_val:
                    rule_matched = True
                elif op == "lte" and actual_val <= target_val:
                    rule_matched = True
                elif op == "eq" and actual_val == target_val:
                    rule_matched = True

            if rule_matched:
                severity = rule.get("severity", "requires_approval")
                triggered.append({
                    "policy_id": rule["policy_id"],
                    "name": rule["name"],
                    "severity": severity,
                })
                if severity == "blocked":
                    has_blocking = True
                else:
                    has_approval = True

        if has_blocking:
            gov_tier = "BLOCKED"
            can_auto = False
            req_appr = False
            is_blk = True
            summary = f"Transaction strictly blocked by policy rule: {triggered[0]['name']}."
        elif has_approval:
            gov_tier = "REQUIRES APPROVAL"
            can_auto = False
            req_appr = True
            is_blk = False
            summary = f"Execution paused pending human review due to {len(triggered)} triggered governance policy rule(s)."
        else:
            gov_tier = "AUTONOMOUS"
            can_auto = True
            req_appr = False
            is_blk = False
            summary = "Transaction complies with all policy thresholds. Safe for autonomous execution."

        return PolicyEvaluationResult(
            can_auto_proceed=can_auto,
            requires_human_approval=req_appr,
            is_blocked=is_blk,
            triggered_rules=triggered,
            governance_tier=gov_tier,
            policy_version=target_version or "v1.4",
            summary=summary,
        )

    @classmethod
    async def simulate(
        cls,
        db: AsyncSession,
        org_id: str,
        target_version: str,
        simulated_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Simulates transaction approval behavior under a specific policy version."""
        eval_res = await cls.evaluate_context(
            db=db,
            org_id=org_id,
            context=simulated_context,
            target_version=target_version,
        )
        return {
            "status": "success",
            "simulated_policy_version": target_version,
            "governance_tier": eval_res.governance_tier,
            "can_auto_proceed": eval_res.can_auto_proceed,
            "requires_human_approval": eval_res.requires_human_approval,
            "is_blocked": eval_res.is_blocked,
            "triggered_rules": eval_res.triggered_rules,
            "summary": eval_res.summary,
            "simulated_at": datetime.now(timezone.utc).isoformat(),
        }
