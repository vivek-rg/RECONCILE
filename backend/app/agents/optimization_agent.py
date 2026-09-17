import time
from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from app.engines.optimization.optimizer import supply_chain_optimizer
from app.schemas.optimization import (
    OptimizationRequestSchema,
    ObjectiveWeightsSchema,
    OptimizationConstraintsSchema,
)
from app.schemas.agent import AgentStepOutputSchema


class OptimizationAgent:
    """
    Optimization Agent: Formulates the MILP mathematical programming problem
    and delegates directly to Google OR-Tools to determine the global optimal allocation.
    """

    async def execute(
        self, session: AsyncSession, scenario_type: str, data_output: Dict[str, Any], params: Dict[str, Any]
    ) -> AgentStepOutputSchema:
        start = time.time()
        findings = []

        target_skus = data_output.get("supplied_skus", [data_output.get("product_sku", "MCU-32X-PRO")])
        
        # Build constraints based on scenario
        constraints = OptimizationConstraintsSchema(
            max_supplier_allocation_pct=65.0 if scenario_type != "CONCENTRATION" else params.get("max_target_allocation_pct", 50.0),
            enforce_moq=True,
            allow_backup_suppliers=True,
        )

        if scenario_type == "DISRUPTION":
            disrupted_code = data_output.get("supplier_code", params.get("supplier_code"))
            if disrupted_code:
                constraints.disrupted_supplier_codes = [disrupted_code]

        if scenario_type == "PRICE_SHOCK":
            sup_code = data_output.get("supplier_code", params.get("supplier_code"))
            price_pct = params.get("price_increase_pct", 15.0)
            # Create overrides
            overrides = {}
            for sku in target_skus:
                overrides[sku] = params.get("new_price", 20.0)
            constraints.price_overrides = {sup_code: overrides} if sup_code else {}

        opt_req = OptimizationRequestSchema(
            scenario_type=scenario_type,
            product_skus=target_skus[:5],  # Optimize top affected SKUs
            planning_horizon_days=30,
            weights=ObjectiveWeightsSchema(
                cost_weight=0.45,
                risk_weight=0.35,
                lead_time_weight=0.10,
                reliability_weight=0.10,
            ),
            constraints=constraints,
        )

        opt_res = await supply_chain_optimizer.optimize(session, opt_req)

        payload = {
            "run_id": opt_res.run_id,
            "status": opt_res.status.value,
            "solver_name": opt_res.solver_name,
            "solve_time_ms": opt_res.solve_time_ms,
            "cost_savings_usd": opt_res.comparison.cost_savings_usd,
            "cost_savings_pct": opt_res.comparison.cost_savings_pct,
            "risk_reduction_points": opt_res.comparison.risk_reduction_points,
            "risk_reduction_pct": opt_res.comparison.risk_reduction_pct,
            "active_suppliers_count": opt_res.comparison.optimized_strategy.active_suppliers_count,
            "allocations_summary": [
                {
                    "supplier_code": a.supplier_code,
                    "product_sku": a.product_sku,
                    "allocated_qty": a.recommended_quantity,
                    "allocation_pct": a.recommended_allocation_pct,
                    "unit_cost": a.unit_cost_usd,
                }
                for a in opt_res.allocations if a.recommended_quantity > 0
            ],
            "comparison": opt_res.comparison.model_dump(),
        }

        findings.append(f"OR-Tools MILP Solver ({opt_res.solver_name}) reached {opt_res.status.value} in {opt_res.solve_time_ms}ms.")
        findings.append(f"Optimized strategy achieves ${opt_res.comparison.cost_savings_usd:,.2f} savings with {opt_res.comparison.risk_reduction_points:+.1f} pts risk reduction.")

        duration_ms = int((time.time() - start) * 1000)
        return AgentStepOutputSchema(
            agent_name="Optimization Agent",
            step_order=5,
            status="COMPLETED",
            execution_duration_ms=duration_ms,
            summary=f"Solved optimal allocation: ${opt_res.comparison.cost_savings_usd:,.2f} savings, risk reduced by {opt_res.comparison.risk_reduction_pct:.1f}%.",
            output_payload=payload,
            key_findings=findings,
        )


optimization_agent = OptimizationAgent()
