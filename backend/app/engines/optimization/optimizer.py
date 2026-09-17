import time
import uuid
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
from ortools.linear_solver import pywraplp
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import (
    Supplier,
    SupplierProfile,
    Product,
    ProductCategory,
    SupplierPrice,
    SupplierCapacity,
    OptimizationRun,
    OptimizationResult,
    OptimizationStatus,
    AuditLog,
    AuditAction,
)
from app.schemas.optimization import (
    OptimizationRequestSchema,
    OptimizationRunResponseSchema,
    StrategyComparisonSchema,
    StrategyComparisonMetricsSchema,
    SupplierAllocationItemSchema,
)


class SupplyChainOptimizer:
    """
    Mixed-Integer Linear Programming (MILP) Multi-Objective Supplier Allocation Optimizer using Google OR-Tools.
    Solves optimal order allocation balancing cost, risk, lead time, and reliability under strict enterprise constraints.
    """

    async def optimize(
        self, session: AsyncSession, request: OptimizationRequestSchema
    ) -> OptimizationRunResponseSchema:
        start_time = time.time()

        # 1. Fetch Candidates (Products, Suppliers, Pricing, Capacities)
        prod_stmt = select(Product).options(
            selectinload(Product.supplier_prices).selectinload(SupplierPrice.supplier).selectinload(Supplier.profile),
            selectinload(Product.category),
            selectinload(Product.inventory_records),
        )
        if request.product_skus:
            target_skus = [sku.upper() for sku in request.product_skus]
            prod_stmt = prod_stmt.where(Product.sku.in_(target_skus))

        products = (await session.execute(prod_stmt)).scalars().all()
        if not products:
            raise ValueError("No products found matching optimization criteria.")

        # 2. Setup OR-Tools MILP Solver
        solver = pywraplp.Solver.CreateSolver("SCIP")
        if not solver:
            solver = pywraplp.Solver.CreateSolver("CBC")
        if not solver:
            solver = pywraplp.Solver.CreateSolver("GLOP")
        if not solver:
            raise RuntimeError("Could not initialize Google OR-Tools linear solver (SCIP/CBC/GLOP).")

        solver_name = solver.SolverVersion() if hasattr(solver, "SolverVersion") else "OR-Tools MILP Solver"

        # 3. Create Decision Variables & Collect Candidate Parameters
        # x[(s_id, p_id)] = continuous quantity allocated
        # y[(s_id, p_id)] = binary 0/1 whether supplier is activated
        x_vars = {}
        y_vars = {}
        candidate_data = {}
        demand_by_product = {}
        supplier_capacities = {}
        supplier_obj_data = {}

        for prod in products:
            # Monthly planning demand
            daily_demand = max(5.0, prod.target_inventory / 30.0)
            req_demand = int(daily_demand * request.planning_horizon_days)
            demand_by_product[prod.id] = req_demand

            for sp in prod.supplier_prices:
                sup = sp.supplier
                prof = sup.profile

                # Check if disrupted
                if sup.code in request.constraints.disrupted_supplier_codes:
                    continue
                if not request.constraints.allow_backup_suppliers and sup.tier == "BACKUP":
                    continue

                # Pricing override check
                override_price = None
                if sup.code in request.constraints.price_overrides:
                    override_price = request.constraints.price_overrides[sup.code].get(prod.sku)
                unit_price = override_price if override_price is not None else sp.unit_price

                # Available capacity
                avail_cap = prof.available_monthly_capacity_units if prof else 20000
                supplier_capacities[sup.id] = avail_cap
                supplier_obj_data[sup.id] = {
                    "code": sup.code,
                    "name": sup.name,
                    "risk": prof.overall_risk_score if prof else 25.0,
                    "reliability": prof.operational_reliability if prof else 90.0,
                    "lead_time": sp.lead_time_days,
                }

                # Decision variables
                x_vars[(sup.id, prod.id)] = solver.NumVar(0.0, float(req_demand), f"x_{sup.code}_{prod.sku}")
                y_vars[(sup.id, prod.id)] = solver.BoolVar(f"y_{sup.code}_{prod.sku}")

                candidate_data[(sup.id, prod.id)] = {
                    "supplier": sup,
                    "product": prod,
                    "unit_price": unit_price,
                    "lead_time": sp.lead_time_days,
                    "moq": sp.min_quantity if request.constraints.enforce_moq else 1,
                    "risk_score": prof.overall_risk_score if prof else 25.0,
                    "reliability": prof.operational_reliability if prof else 90.0,
                }

        # 4. Add Hard Constraints
        # A) Demand Satisfaction: sum_s x_{s, p} == Demand_p
        for prod in products:
            prod_x = [x_vars[(sup_id, p_id)] for (sup_id, p_id) in x_vars if p_id == prod.id]
            if not prod_x:
                raise ValueError(f"No qualified feasible suppliers available for product {prod.sku}.")
            solver.Add(solver.Sum(prod_x) == float(demand_by_product[prod.id]))

        # B) Supplier Capacity Limits: sum_p x_{s, p} <= Capacity_s
        all_supplier_ids = {s_id for (s_id, _) in x_vars}
        for s_id in all_supplier_ids:
            sup_x = [x_vars[(sup_id, p_id)] for (sup_id, p_id) in x_vars if sup_id == s_id]
            cap_limit = float(supplier_capacities.get(s_id, 50000))
            solver.Add(solver.Sum(sup_x) <= cap_limit)

        # C) Single-Supplier Max Allocation Constraint: x_{s, p} <= MaxPct * Demand_p
        max_pct = request.constraints.max_supplier_allocation_pct / 100.0
        for (s_id, p_id), var in x_vars.items():
            req_d = demand_by_product[p_id]
            # If multiple suppliers exist for this SKU and max_pct < 1.0, enforce
            prod_cands = [k for k in x_vars if k[1] == p_id]
            if len(prod_cands) > 1 and max_pct < 1.0:
                solver.Add(var <= float(req_d * max_pct))

        # D) Minimum Order Quantity (MOQ) Constraint: x >= MOQ * y  and  x <= M * y
        M = 1000000.0  # Big-M upper bound
        for (s_id, p_id), x_var in x_vars.items():
            y_var = y_vars[(s_id, p_id)]
            moq_val = float(candidate_data[(s_id, p_id)]["moq"])
            solver.Add(x_var >= moq_val * y_var)
            solver.Add(x_var <= M * y_var)

        # 5. Formulate Multi-Objective Function
        # Calculate normalization references
        ref_cost = sum(demand_by_product[p.id] * p.standard_cost for p in products)
        ref_risk = 50.0
        ref_lead = 14.0
        ref_rel = 90.0

        w_cost = request.weights.cost_weight
        w_risk = request.weights.risk_weight
        w_lead = request.weights.lead_time_weight
        w_rel = request.weights.reliability_weight

        objective = solver.Objective()
        for (s_id, p_id), x_var in x_vars.items():
            cand = candidate_data[(s_id, p_id)]
            price = cand["unit_price"]
            risk = cand["risk_score"]
            lead = cand["lead_time"]
            rel = cand["reliability"]

            # Linear objective coefficient for variable x_{s, p}
            cost_term = (w_cost * price) / max(1.0, ref_cost / sum(demand_by_product.values()))
            risk_term = (w_risk * risk * price) / (ref_risk * max(1.0, price))
            lead_term = (w_lead * lead) / ref_lead
            rel_term = -(w_rel * rel) / ref_rel

            coeff = cost_term + risk_term + lead_term + rel_term
            objective.SetCoefficient(x_var, float(coeff))

        objective.SetMinimization()

        # 6. Solve Model
        status_code = solver.Solve()
        solve_duration_ms = int((time.time() - start_time) * 1000)

        is_optimal = status_code == pywraplp.Solver.OPTIMAL
        is_feasible = status_code in [pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE]

        if not is_feasible:
            run_id = str(uuid.uuid4())
            opt_run = OptimizationRun(
                id=run_id,
                scenario_type=request.scenario_type,
                status=OptimizationStatus.INFEASIBLE,
                solver_name=solver_name,
                solve_time_ms=solve_duration_ms,
                objective_value=0.0,
                parameters=request.model_dump(),
            )
            session.add(opt_run)
            await session.commit()
            raise ValueError("Optimization model is infeasible under the current strict constraints and capacity limits.")

        # 7. Extract Solution & Build Comparison Matrix
        allocations: List[SupplierAllocationItemSchema] = []
        total_opt_cost = 0.0
        total_opt_volume = 0
        weighted_opt_risk_sum = 0.0
        weighted_opt_lead_sum = 0.0
        weighted_opt_rel_sum = 0.0
        active_opt_suppliers = set()

        total_base_cost = 0.0
        weighted_base_risk_sum = 0.0
        weighted_base_lead_sum = 0.0
        weighted_base_rel_sum = 0.0
        active_base_suppliers = set()

        for (s_id, p_id), x_var in x_vars.items():
            cand = candidate_data[(s_id, p_id)]
            sup = cand["supplier"]
            prod = cand["product"]
            req_d = demand_by_product[p_id]
            
            allocated_qty = int(round(x_var.solution_value()))
            alloc_pct = round((allocated_qty / max(1, req_d)) * 100.0, 1)

            # Baseline allocation representation (incumbent vs alternatives)
            is_incumbent = (sup.id == prod.supplier_prices[0].supplier_id)
            base_alloc_pct = 80.0 if is_incumbent else (20.0 / max(1, len(prod.supplier_prices) - 1))
            base_qty = int(round((base_alloc_pct / 100.0) * req_d))

            line_cost = allocated_qty * cand["unit_price"]
            total_opt_cost += line_cost
            total_opt_volume += allocated_qty
            
            if allocated_qty > 0:
                weighted_opt_risk_sum += allocated_qty * cand["risk_score"]
                weighted_opt_lead_sum += allocated_qty * cand["lead_time"]
                weighted_opt_rel_sum += allocated_qty * cand["reliability"]
                active_opt_suppliers.add(sup.id)

            base_line_cost = base_qty * cand["unit_price"]
            total_base_cost += base_line_cost
            if base_qty > 0:
                weighted_base_risk_sum += base_qty * cand["risk_score"]
                weighted_base_lead_sum += base_qty * cand["lead_time"]
                weighted_base_rel_sum += base_qty * cand["reliability"]
                active_base_suppliers.add(sup.id)

            allocations.append(
                SupplierAllocationItemSchema(
                    supplier_id=sup.id,
                    supplier_code=sup.code,
                    supplier_name=sup.name,
                    product_sku=prod.sku,
                    product_name=prod.name,
                    current_allocation_pct=base_alloc_pct,
                    recommended_allocation_pct=alloc_pct,
                    current_quantity=base_qty,
                    recommended_quantity=allocated_qty,
                    unit_cost_usd=round(cand["unit_price"], 2),
                    total_cost_usd=round(line_cost, 2),
                    lead_time_days=cand["lead_time"],
                    supplier_risk_score=cand["risk_score"],
                    is_active_in_solution=allocated_qty > 0,
                )
            )

        # Summary Metrics
        opt_avg_risk = round(weighted_opt_risk_sum / max(1, total_opt_volume), 1)
        opt_avg_lead = round(weighted_opt_lead_sum / max(1, total_opt_volume), 1)
        opt_avg_rel = round(weighted_opt_rel_sum / max(1, total_opt_volume), 1)

        base_avg_risk = round(weighted_base_risk_sum / max(1, total_opt_volume), 1)
        base_avg_lead = round(weighted_base_lead_sum / max(1, total_opt_volume), 1)
        base_avg_rel = round(weighted_base_rel_sum / max(1, total_opt_volume), 1)

        cost_savings = round(total_base_cost - total_opt_cost, 2)
        cost_savings_pct = round((cost_savings / max(1.0, total_base_cost)) * 100.0, 1)
        risk_red = round(base_avg_risk - opt_avg_risk, 1)
        risk_red_pct = round((risk_red / max(1.0, base_avg_risk)) * 100.0, 1)
        lead_delta = round(opt_avg_lead - base_avg_lead, 1)

        comparison = StrategyComparisonSchema(
            current_strategy=StrategyComparisonMetricsSchema(
                total_cost_usd=round(total_base_cost, 2),
                total_volume_units=total_opt_volume,
                weighted_average_risk_score=base_avg_risk,
                weighted_average_lead_time_days=base_avg_lead,
                weighted_average_reliability_pct=base_avg_rel,
                active_suppliers_count=len(active_base_suppliers),
            ),
            optimized_strategy=StrategyComparisonMetricsSchema(
                total_cost_usd=round(total_opt_cost, 2),
                total_volume_units=total_opt_volume,
                weighted_average_risk_score=opt_avg_risk,
                weighted_average_lead_time_days=opt_avg_lead,
                weighted_average_reliability_pct=opt_avg_rel,
                active_suppliers_count=len(active_opt_suppliers),
            ),
            cost_savings_usd=cost_savings,
            cost_savings_pct=cost_savings_pct,
            risk_reduction_points=risk_red,
            risk_reduction_pct=risk_red_pct,
            lead_time_delta_days=lead_delta,
            summary_verdict=(
                f"Optimal allocation achieves ${cost_savings:,.2f} ({cost_savings_pct:+.1f}%) procurement savings "
                f"while reducing network risk by {risk_red:+.1f} pts ({risk_red_pct:+.1f}%) across {len(active_opt_suppliers)} diversified vendors."
            ),
        )

        # 8. Persist Run & Results into Database
        run_id = str(uuid.uuid4())
        opt_run = OptimizationRun(
            id=run_id,
            scenario_type=request.scenario_type,
            status=OptimizationStatus.OPTIMAL if is_optimal else OptimizationStatus.FEASIBLE,
            solver_name=solver_name,
            solve_time_ms=solve_duration_ms,
            objective_value=round(solver.Objective().Value(), 4),
            weights_applied=request.weights.model_dump(),
            baseline_total_cost=round(total_base_cost, 2),
            optimized_total_cost=round(total_opt_cost, 2),
            cost_savings=cost_savings,
            cost_savings_pct=cost_savings_pct,
            baseline_risk_score=base_avg_risk,
            optimized_risk_score=opt_avg_risk,
            risk_reduction_pct=risk_red_pct,
            baseline_avg_lead_time_days=base_avg_lead,
            optimized_avg_lead_time_days=opt_avg_lead,
            constraints_summary=request.constraints.model_dump(),
            parameters=request.model_dump(),
        )

        for alloc in allocations:
            res_item = OptimizationResult(
                id=str(uuid.uuid4()),
                run_id=run_id,
                supplier_id=alloc.supplier_id,
                product_id=next(p.id for p in products if p.sku == alloc.product_sku),
                current_allocation_pct=alloc.current_allocation_pct,
                recommended_allocation_pct=alloc.recommended_allocation_pct,
                current_quantity=alloc.current_quantity,
                recommended_quantity=alloc.recommended_quantity,
                unit_cost=alloc.unit_cost_usd,
                total_allocated_cost=alloc.total_cost_usd,
                lead_time_days=alloc.lead_time_days,
                supplier_risk_score=alloc.supplier_risk_score,
            )
            opt_run.results.append(res_item)

        session.add(opt_run)

        # Record Audit
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action=AuditAction.OPTIMIZATION_SOLVED,
            actor_type="SYSTEM:OptimizationEngine",
            entity_type="OPTIMIZATION_RUN",
            entity_id=run_id,
            summary=f"Solved {request.scenario_type} allocation MILP: savings=${cost_savings:,.2f} ({cost_savings_pct:+.1f}%), risk_red={risk_red:+.1f}pts.",
            metadata_json={"scenario": request.scenario_type, "solve_time_ms": solve_duration_ms},
        )
        session.add(audit)
        await session.commit()

        return OptimizationRunResponseSchema(
            run_id=run_id,
            scenario_type=request.scenario_type,
            status=opt_run.status,
            solver_name=solver_name,
            solve_time_ms=solve_duration_ms,
            objective_value=round(solver.Objective().Value(), 4),
            comparison=comparison,
            allocations=allocations,
            constraints_summary=request.constraints.model_dump(),
            created_at=opt_run.created_at,
        )


supply_chain_optimizer = SupplyChainOptimizer()
