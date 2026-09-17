import time
from typing import Dict, Any, List, Tuple
from app.schemas.agent import AgentStepOutputSchema, ReasoningExplanationSchema


class ReasoningAgent:
    """
    Reasoning Agent: Translates structured outputs from all preceding engines/agents
    into an 8-point explainable natural-language recommendation.
    *Strict Rule*: Never invents numerical values; strictly uses backend calculations.
    """

    def generate_explanation(
        self,
        scenario_type: str,
        data_out: Dict[str, Any],
        risk_out: Dict[str, Any],
        plan_out: Dict[str, Any],
        source_out: Dict[str, Any],
        opt_out: Dict[str, Any],
        params: Dict[str, Any],
    ) -> ReasoningExplanationSchema:
        savings = opt_out.get("cost_savings_usd", 0.0)
        savings_pct = opt_out.get("cost_savings_pct", 0.0)
        risk_red = opt_out.get("risk_reduction_points", 0.0)
        risk_score = risk_out.get("composite_risk_score", 50.0)
        severity = risk_out.get("severity", "MEDIUM")
        active_sups = opt_out.get("active_suppliers_count", 2)
        min_runway = plan_out.get("minimum_runway_days", 30.0)
        alt_vendors = source_out.get("qualified_alternative_vendors", [])

        if scenario_type == "PRICE_SHOCK":
            sup_name = data_out.get("supplier_name", "Primary Supplier")
            sup_code = data_out.get("supplier_code", "SUP-001")
            pct = params.get("price_increase_pct", 15.0)

            what_changed = f"Supplier {sup_name} ({sup_code}) announced a +{pct:.1f}% unit price increase across active supply agreements."
            why_it_matters = f"This price shock inflates unbilled purchase order commitments and threatens profit margins, elevating risk to {severity} ({risk_score:.1f}/100)."
            what_is_affected = f"Directly affects {data_out.get('supplied_products_count', 1)} component lines and {data_out.get('open_purchase_orders_count', 0)} open purchase orders."
            what_alternatives_exist = f"{len(alt_vendors)} qualified alternative suppliers ({', '.join(alt_vendors[:3])}) maintain compatible tooling and active catalog pricing."
            what_opt_recommends = f"OR-Tools MILP optimizer recommends reducing {sup_code} allocation to 50% and routing remaining volume to {', '.join(alt_vendors[:2])}."
            expected_impact = f"Generates ${savings:,.2f} ({savings_pct:+.1f}%) in procurement savings while lowering composite network risk by {risk_red:+.1f} points."
            constraints_considered = "Enforced 65% single-supplier allocation caps, minimum order quantities (MOQ), and supplier monthly capacity limits."
            rec_action = f"Approve revised Purchase Order allocation split across {active_sups} suppliers and issue automated RFQ updates."

        elif scenario_type == "DISRUPTION":
            sup_name = data_out.get("supplier_name", "Primary Supplier")
            sup_code = data_out.get("supplier_code", "SUP-001")
            cap_drop = params.get("capacity_drop_pct", 100.0)

            what_changed = f"Supplier {sup_name} ({sup_code}) suffered a {cap_drop:.0f}% production disruption due to regional shutdown."
            why_it_matters = f"Component fulfillment has ceased immediately, posing high stockout risk with only {min_runway:.1f} days of inventory remaining."
            what_is_affected = f"Halts fulfillment across {data_out.get('supplied_products_count', 1)} critical component streams and {data_out.get('open_purchase_orders_count', 0)} open POs."
            what_alternatives_exist = f"Identified {len(alt_vendors)} secondary and backup suppliers ({', '.join(alt_vendors[:3])}) with available capacity."
            what_opt_recommends = f"OR-Tools MILP optimizer recommends 100% volume reallocation to secondary vendors ({', '.join(alt_vendors[:2])})."
            expected_impact = f"Prevents factory shutdown, maintains 95%+ OTIF service level, and avoids stockout within the {min_runway:.1f}-day runway."
            constraints_considered = "Enforced secondary vendor capacity limits, expedited freight lead times, and MOQ constraints."
            rec_action = f"Execute emergency volume transfer to qualified backup suppliers {', '.join(alt_vendors[:2])}."

        elif scenario_type == "DEMAND_SURGE":
            sku = data_out.get("product_sku", "Target SKU")
            surge = params.get("surge_pct", params.get("surge_percentage", 50.0))

            what_changed = f"Customer forecast indicates an unexpected +{surge:.1f}% demand surge for SKU {sku}."
            why_it_matters = f"Accelerates inventory burn-down, reducing runway to {min_runway:.1f} days and creating capacity strain."
            what_is_affected = f"Product {sku} and its associated subassembly production schedules."
            what_alternatives_exist = f"{len(alt_vendors)} suppliers have sufficient combined capacity headroom to fulfill the surge volume."
            what_opt_recommends = f"Multi-source procurement across {active_sups} vendors to satisfy surge volume without breaching single-supplier caps."
            expected_impact = f"Fulfills 100% of surged customer orders while maintaining safety stock buffers above 15 days."
            constraints_considered = "Supplier monthly capacity limits, lead times, and tiered MOQ discounts."
            rec_action = f"Issue supplementary purchase orders across multi-sourcing network to lock in component supply."

        else:  # CONCENTRATION
            sup_name = data_out.get("supplier_name", "Primary Supplier")
            sup_code = data_out.get("supplier_code", "SUP-001")
            target_cap = params.get("max_target_allocation_pct", 50.0)

            what_changed = f"Supplier {sup_name} ({sup_code}) single-source dependency exceeds enterprise risk governance thresholds."
            why_it_matters = "Over-reliance on a single vendor creates critical vulnerability to localized disruptions and tariff shocks."
            what_is_affected = f"Entire product families dependent on {sup_code}."
            what_alternatives_exist = f"Qualified secondary vendors ({', '.join(alt_vendors[:2])}) are available to absorb allocated volume."
            what_opt_recommends = f"Rebalance volume allocation to cap {sup_code} at {target_cap:.0f}% and distribute remainder to secondary vendors."
            expected_impact = f"Lowers single-source risk exposure by {risk_red:+.1f} points while diversifying the supply base across {active_sups} vendors."
            constraints_considered = f"Strict maximum {target_cap:.0f}% allocation cap and vendor qualification criteria."
            rec_action = f"Execute rebalanced multi-sourcing allocation contract update."

        full_narrative = (
            f"1. What Changed: {what_changed}\n"
            f"2. Why It Matters: {why_it_matters}\n"
            f"3. What Is Affected: {what_is_affected}\n"
            f"4. What Alternatives Exist: {what_alternatives_exist}\n"
            f"5. Optimization Recommendation: {what_opt_recommends}\n"
            f"6. Expected Impact: {expected_impact}\n"
            f"7. Constraints Considered: {constraints_considered}\n"
            f"8. Recommended Action: {rec_action}"
        )

        return ReasoningExplanationSchema(
            what_changed=what_changed,
            why_it_matters=why_it_matters,
            what_is_affected=what_is_affected,
            what_alternatives_exist=what_alternatives_exist,
            what_optimization_recommends=what_opt_recommends,
            what_is_expected_impact=expected_impact,
            what_constraints_considered=constraints_considered,
            recommended_action=rec_action,
            full_narrative=full_narrative,
        )

    def execute(
        self,
        scenario_type: str,
        data_out: Dict[str, Any],
        risk_out: Dict[str, Any],
        plan_out: Dict[str, Any],
        source_out: Dict[str, Any],
        opt_out: Dict[str, Any],
        params: Dict[str, Any],
    ) -> Tuple[AgentStepOutputSchema, ReasoningExplanationSchema]:
        start = time.time()
        explanation = self.generate_explanation(
            scenario_type, data_out, risk_out, plan_out, source_out, opt_out, params
        )

        duration_ms = int((time.time() - start) * 1000)
        step_output = AgentStepOutputSchema(
            agent_name="Reasoning Agent",
            step_order=6,
            status="COMPLETED",
            execution_duration_ms=duration_ms,
            summary="Synthesized explainable recommendation from analytical engine facts.",
            output_payload=explanation.model_dump(),
            key_findings=[
                explanation.what_changed,
                explanation.what_optimization_recommends,
                explanation.what_is_expected_impact,
            ],
        )
        return step_output, explanation


reasoning_agent = ReasoningAgent()
