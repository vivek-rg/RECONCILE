"""Constrained Sourcing Optimization Engine using Google OR-Tools MILP Solver.

Formulation:
Mixed-Integer Linear Program (MILP) solving multi-PO allocation across capacity-constrained backup suppliers.
Objective:
Minimize total procurement cost + fixed supplier onboarding/switching cost + risk penalties.
Subject to:
1. Exact demand satisfaction for all affected purchase order quantities.
2. Individual supplier product and total monthly capacity caps.
3. Minimum Order Quantity (MOQ) binary lower bounds.
4. "No-Action" hurdle: If total switching cost + new price exceeds baseline, returns no_action.
"""

from typing import List, Dict, Any, Optional
from ortools.linear_solver import pywraplp
from app.optimization.mcda_scoring import score_supplier_candidate


def solve_constrained_sourcing(
    demand_orders: List[Dict[str, Any]],
    candidate_suppliers: List[Dict[str, Any]],
    switching_cost_per_new_supplier: float = 450.0,
    risk_penalty_weight: float = 0.50,
) -> Dict[str, Any]:
    """Solve the multi-order capacity-constrained sourcing allocation problem via Google OR-Tools.

    Parameters:
    - demand_orders: List of dicts with keys: {'po_id', 'product_id', 'quantity', 'baseline_unit_price', 'due_date'}
    - candidate_suppliers: List of dicts with keys: {'supplier_id', 'name', 'location', 'reliability_score', 'lat', 'lng', 'is_existing_partner', 'matched_product': {'price', 'lead_time_days', 'capacity', 'min_order_qty'}}
    """
    if not demand_orders or not candidate_suppliers:
        return {
            "status": "infeasible",
            "reason": "Missing demand orders or qualified candidate suppliers",
            "allocations": [],
            "total_cost": 0.0,
            "baseline_cost": 0.0,
            "expected_savings": 0.0,
            "is_no_action": True,
        }

    # Baseline cost calculation
    total_baseline_cost = sum(o["quantity"] * o["baseline_unit_price"] for o in demand_orders)

    # Initialize OR-Tools CBC / SCIP solver
    solver = pywraplp.Solver.CreateSolver("SCIP")
    if not solver:
        solver = pywraplp.Solver.CreateSolver("CBC")
    if not solver:
        solver = pywraplp.Solver.CreateSolver("GLOP")

    num_orders = len(demand_orders)
    num_suppliers = len(candidate_suppliers)

    # Decision variables
    # x[i][j]: continuous quantity of order i assigned to supplier j
    x = {}
    # y[i][j]: binary variable indicating if supplier j delivers order i (for MOQ)
    y = {}
    # u[j]: binary variable indicating if supplier j is activated (for switching cost)
    u = {}

    for j in range(num_suppliers):
        u[j] = solver.BoolVar(f"u_{j}")
        for i in range(num_orders):
            x[i, j] = solver.NumVar(0.0, float(demand_orders[i]["quantity"]), f"x_{i}_{j}")
            y[i, j] = solver.BoolVar(f"y_{i}_{j}")

    # 1. Demand Constraints: For each order i, sum_j x[i, j] == order_qty
    for i in range(num_orders):
        order_qty = float(demand_orders[i]["quantity"])
        solver.Add(solver.Sum([x[i, j] for j in range(num_suppliers)]) == order_qty)

    # 2. Supplier Capacity Constraints: For each supplier j, sum_i x[i, j] <= capacity_j * u[j]
    for j in range(num_suppliers):
        supp_cap = float(candidate_suppliers[j]["matched_product"]["capacity"])
        solver.Add(solver.Sum([x[i, j] for i in range(num_orders)]) <= supp_cap * u[j])

    # 3. MOQ and Big-M Linking Constraints
    for i in range(num_orders):
        order_qty = float(demand_orders[i]["quantity"])
        for j in range(num_suppliers):
            moq = float(candidate_suppliers[j]["matched_product"].get("min_order_qty", 0.0))
            # x[i, j] >= MOQ * y[i, j]
            solver.Add(x[i, j] >= moq * y[i, j])
            # x[i, j] <= order_qty * y[i, j]
            solver.Add(x[i, j] <= order_qty * y[i, j])
            # y[i, j] <= u[j]
            solver.Add(y[i, j] <= u[j])

    # Objective function formulation:
    # min sum_{i,j} (unit_price * x[i, j] + risk_penalty * x[i, j]) + sum_j (switching_cost * u[j])
    obj_terms = []
    for i in range(num_orders):
        for j in range(num_suppliers):
            unit_price = float(candidate_suppliers[j]["matched_product"]["price"])
            # Risk penalty: higher penalty for lower reliability
            rel = float(candidate_suppliers[j].get("reliability_score", 0.95))
            risk_penalty = (1.0 - rel) * unit_price * risk_penalty_weight
            cost_coeff = unit_price + risk_penalty
            obj_terms.append(cost_coeff * x[i, j])

    for j in range(num_suppliers):
        is_existing = candidate_suppliers[j].get("is_existing_partner", False)
        fixed_switch_cost = 0.0 if is_existing else switching_cost_per_new_supplier
        if fixed_switch_cost > 0:
            obj_terms.append(fixed_switch_cost * u[j])

    solver.Minimize(solver.Sum(obj_terms))

    # Solve
    status = solver.Solve()

    if status not in [pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE]:
        return {
            "status": "infeasible",
            "reason": "Total backup supplier capacity insufficient to satisfy order demand or MOQ boundaries violated.",
            "allocations": [],
            "total_cost": 0.0,
            "baseline_cost": round(total_baseline_cost, 2),
            "expected_savings": 0.0,
            "is_no_action": True,
        }

    # Extract allocations
    allocations = []
    total_reallocation_cost = 0.0
    total_switching_cost = 0.0

    for i in range(num_orders):
        po = demand_orders[i]
        for j in range(num_suppliers):
            qty = x[i, j].solution_value()
            if qty > 0.01:
                supp = candidate_suppliers[j]
                price = supp["matched_product"]["price"]
                subtotal = qty * price
                total_reallocation_cost += subtotal
                allocations.append({
                    "purchase_order_id": po["po_id"],
                    "product_id": po["product_id"],
                    "allocated_quantity": round(qty, 2),
                    "supplier_id": supp["supplier_id"],
                    "supplier_name": supp["name"],
                    "location": supp["location"],
                    "unit_price": round(price, 2),
                    "lead_time_days": supp["matched_product"]["lead_time_days"],
                    "reliability_score": supp.get("reliability_score", 0.95),
                    "subtotal_cost": round(subtotal, 2),
                })

    for j in range(num_suppliers):
        if u[j].solution_value() > 0.5:
            if not candidate_suppliers[j].get("is_existing_partner", False):
                total_switching_cost += switching_cost_per_new_supplier

    total_cost = total_reallocation_cost + total_switching_cost
    expected_savings = total_baseline_cost - total_cost

    # Economic hurdle check: If expected_savings <= 0 or cost exceeds baseline, return no_action
    is_no_action = bool(total_cost >= total_baseline_cost or not allocations)

    return {
        "status": "optimal" if status == pywraplp.Solver.OPTIMAL else "feasible",
        "solver": solver.SolverVersion() if hasattr(solver, "SolverVersion") else "OR-Tools MILP",
        "total_cost": round(total_cost, 2),
        "total_procurement_cost": round(total_reallocation_cost, 2),
        "total_switching_cost": round(total_switching_cost, 2),
        "baseline_cost": round(total_baseline_cost, 2),
        "expected_savings": round(expected_savings, 2),
        "is_no_action": is_no_action,
        "allocations": allocations,
        "allocated_suppliers_count": len(set(a["supplier_id"] for a in allocations)),
    }
