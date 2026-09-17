import time
from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from app.engines.risk.risk_engine import risk_engine
from app.schemas.agent import AgentStepOutputSchema


class RiskAgent:
    """
    Risk Agent: Evaluates event risk vector, probability, severity,
    and models downstream risk propagation to dependent nodes.
    """

    async def execute(
        self, session: AsyncSession, scenario_type: str, data_output: Dict[str, Any], params: Dict[str, Any]
    ) -> AgentStepOutputSchema:
        start = time.time()
        findings = []
        payload = {}

        if scenario_type == "PRICE_SHOCK":
            pct = params.get("price_increase_pct", 15.0)
            prob = 0.95
            impact = min(100.0, pct * 3.5)
            comp_score = risk_engine.calculate_composite_score(prob, impact)
            severity = risk_engine.determine_severity(comp_score).value

            payload = {
                "risk_category": "PRICE_VOLATILITY",
                "probability": prob,
                "impact_score": impact,
                "composite_risk_score": comp_score,
                "severity": severity,
                "propagation_scope": f"Affects {data_output.get('supplied_products_count', 1)} products and future margin health.",
            }
            findings.append(f"Price Shock event calculated at severity level '{severity}' (Composite Risk: {comp_score:.1f}/100).")
            findings.append(f"Financial risk propagates across {data_output.get('open_purchase_orders_count', 0)} active unbilled POs.")

        elif scenario_type == "DISRUPTION":
            cap_drop = params.get("capacity_drop_pct", 100.0)
            prob = 0.90
            impact = 90.0 if cap_drop >= 80 else 65.0
            comp_score = risk_engine.calculate_composite_score(prob, impact)
            severity = risk_engine.determine_severity(comp_score).value

            payload = {
                "risk_category": "SUPPLIER_DISRUPTION",
                "probability": prob,
                "impact_score": impact,
                "composite_risk_score": comp_score,
                "severity": severity,
                "lost_capacity_pct": cap_drop,
            }
            findings.append(f"Disruption classified as '{severity}' operational severity.")
            findings.append(f"Immediate fulfillment halt on {data_output.get('supplied_products_count', 1)} critical component streams.")

        elif scenario_type == "DEMAND_SURGE":
            surge = params.get("surge_pct", params.get("surge_percentage", 50.0))
            prob = 0.85
            impact = 70.0
            comp_score = risk_engine.calculate_composite_score(prob, impact)
            severity = risk_engine.determine_severity(comp_score).value

            payload = {
                "risk_category": "CAPACITY_CONSTRAINT",
                "probability": prob,
                "impact_score": impact,
                "composite_risk_score": comp_score,
                "severity": severity,
                "stockout_risk": "HIGH",
            }
            findings.append(f"Surge creates high capacity bottleneck risk ({severity}).")

        elif scenario_type == "CONCENTRATION":
            prob = 0.75
            impact = 75.0
            comp_score = risk_engine.calculate_composite_score(prob, impact)
            severity = risk_engine.determine_severity(comp_score).value

            payload = {
                "risk_category": "SINGLE_SOURCE_CONCENTRATION",
                "probability": prob,
                "impact_score": impact,
                "composite_risk_score": comp_score,
                "severity": severity,
            }
            findings.append(f"Single-source concentration breaches governance guidelines (Severity: {severity}).")

        duration_ms = int((time.time() - start) * 1000)
        return AgentStepOutputSchema(
            agent_name="Risk Agent",
            step_order=2,
            status="COMPLETED",
            execution_duration_ms=duration_ms,
            summary=f"Evaluated risk vectors for {scenario_type}: {payload.get('severity')} severity ({payload.get('composite_risk_score')} pts).",
            output_payload=payload,
            key_findings=findings,
        )


risk_agent = RiskAgent()
