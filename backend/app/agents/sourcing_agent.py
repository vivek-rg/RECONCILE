"""Sourcing Agent (Agent 2/4).

Scope:
- Wraps candidate supplier discovery, common-cause blast-radius elimination, MCDA scoring, and Google OR-Tools MILP optimization.
- Receives affected orders from Monitoring Agent and solves the optimal constrained reallocation.
- Purely deterministic: ZERO LLM calls, zero writes outside action_json and score_breakdown_json.
"""

from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.models.supplier import Supplier, SupplierProduct
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.optimization.mcda_scoring import score_supplier_candidate
from app.optimization.constraints import filter_qualified_suppliers
from app.optimization.sourcing_optimizer import solve_constrained_sourcing
from app.intelligence.risk_engine import haversine_distance_km


class SourcingAgent:
    """Agent responsible for candidate qualification, MCDA ranking, and MILP allocation."""

    def __init__(self):
        self.agent_name = "SOURCING_AGENT"

    def optimize_sourcing(
        self,
        monitoring_output: Dict[str, Any],
        db: Session
    ) -> Dict[str, Any]:
        """Find, filter, score, and allocate backup suppliers for affected purchase orders."""
        affected_po_ids = monitoring_output.get("affected_purchase_order_ids", [])
        disrupted_supplier_ids = set(monitoring_output.get("disrupted_supplier_ids", []))
        
        if not affected_po_ids:
            return {
                "status": "no_action_needed",
                "allocations": [],
                "score_breakdown": {},
                "expected_cost": 0.0,
                "baseline_cost": 0.0,
                "expected_savings": 0.0,
                "is_no_action": True,
                "allocated_suppliers_count": 0,
            }

        # 1. Fetch line items for affected purchase orders
        affected_pos = db.query(PurchaseOrder).filter(PurchaseOrder.id.in_(affected_po_ids)).all()
        demand_orders = []
        total_baseline = 0.0
        for po in affected_pos:
            for item in po.items:
                total_baseline += item.quantity * item.price
                demand_orders.append({
                    "po_id": po.id,
                    "product_id": item.product_id,
                    "quantity": item.quantity,
                    "baseline_unit_price": item.price,
                    "due_date": po.date.isoformat()
                })

        # 2. Fetch all active potential backup suppliers
        all_suppliers = db.query(Supplier).filter(
            Supplier.status == "active",
            ~Supplier.id.in_(disrupted_supplier_ids)
        ).all()

        # Build candidate dictionaries with linked products
        candidate_pool = []
        for s in all_suppliers:
            s_prods = []
            for sp in s.supplier_products:
                s_prods.append({
                    "product_id": sp.product_id,
                    "price": sp.price,
                    "lead_time_days": sp.lead_time_days,
                    "capacity": sp.capacity or (s.capacity * 0.3),
                    "min_order_qty": sp.min_order_qty or 50.0,
                })
            candidate_pool.append({
                "supplier_id": s.id,
                "name": s.name,
                "category": s.category,
                "location": s.location,
                "lat": s.lat,
                "lng": s.lng,
                "status": s.status,
                "reliability_score": s.reliability_score,
                "is_existing_partner": s.data_provenance in ["real_pilot", "synthetic"],
                "products": s_prods
            })

        # Disruption epicenter for common-cause exclusion
        disrupted_loc = None
        if monitoring_output.get("location_lat") is not None and monitoring_output.get("location_lng") is not None:
            disrupted_loc = {
                "lat": monitoring_output["location_lat"],
                "lng": monitoring_output["location_lng"],
            }
        disruption_radius = monitoring_output.get("radius_km", 100.0)

        # 3. Filter qualified backup candidates per product needing reallocation
        primary_product_id = demand_orders[0]["product_id"] if demand_orders else ""
        qualified_candidates = filter_qualified_suppliers(
            candidate_suppliers=candidate_pool,
            disrupted_location=disrupted_loc,
            disruption_radius_km=disruption_radius,
            required_product_id=primary_product_id,
            max_lead_time_days=30
        )

        if not qualified_candidates:
            return {
                "status": "infeasible",
                "reason": "No qualified backup suppliers found outside the disruption radius.",
                "allocations": [],
                "score_breakdown": {},
                "expected_cost": 0.0,
                "baseline_cost": round(total_baseline, 2),
                "expected_savings": 0.0,
                "is_no_action": True,
                "allocated_suppliers_count": 0,
            }

        # 4. Compute MCDA Scores for qualified candidates
        prices = [c["matched_product"]["price"] for c in qualified_candidates]
        lts = [c["matched_product"]["lead_time_days"] for c in qualified_candidates]
        dists = [
            haversine_distance_km(
                disrupted_loc["lat"] if disrupted_loc else 30.0,
                disrupted_loc["lng"] if disrupted_loc else -95.0,
                c["lat"],
                c["lng"]
            )
            for c in qualified_candidates
        ]

        min_p, max_p = min(prices), max(prices)
        min_lt, max_lt = min(lts), max(lts)
        min_d, max_d = min(dists), max(dists)

        score_breakdowns = {}
        for idx, cand in enumerate(qualified_candidates):
            mcda = score_supplier_candidate(
                price=cand["matched_product"]["price"],
                min_price=min_p,
                max_price=max_p,
                lead_time_days=cand["matched_product"]["lead_time_days"],
                min_lead_time=min_lt,
                max_lead_time=max_lt,
                reliability_score=cand["reliability_score"],
                distance_km=dists[idx],
                min_distance_km=min_d,
                max_distance_km=max_d
            )
            cand["mcda_score"] = mcda["composite_score"]
            score_breakdowns[cand["supplier_id"]] = {
                "supplier_name": cand["name"],
                "composite_score": mcda["composite_score"],
                "price": cand["matched_product"]["price"],
                "price_score": mcda["price_score"],
                "lead_time_days": cand["matched_product"]["lead_time_days"],
                "lead_time_score": mcda["lead_time_score"],
                "reliability_score": cand["reliability_score"],
                "distance_km": round(dists[idx], 1),
                "distance_score": mcda["distance_score"],
            }

        # 5. Solve OR-Tools MILP allocation across qualified backup suppliers
        optimization_result = solve_constrained_sourcing(
            demand_orders=demand_orders,
            candidate_suppliers=qualified_candidates,
            switching_cost_per_new_supplier=400.0,
            risk_penalty_weight=0.50
        )

        return {
            "status": optimization_result["status"],
            "allocations": optimization_result["allocations"],
            "score_breakdown": score_breakdowns,
            "expected_cost": optimization_result["total_cost"],
            "baseline_cost": optimization_result.get("baseline_cost", round(total_baseline, 2)),
            "expected_savings": optimization_result["expected_savings"],
            "is_no_action": optimization_result["is_no_action"],
            "allocated_suppliers_count": optimization_result.get("allocated_suppliers_count", 0),
        }


sourcing_agent = SourcingAgent()
