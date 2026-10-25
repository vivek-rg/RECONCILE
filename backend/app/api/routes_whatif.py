"""FastAPI routes for What-If scenario simulation.

Enables users to simulate hypothetical disruptions (e.g. Supplier Price +20%, regional storm)
and evaluate OR-Tools optimal allocations without persisting any records to database tables.
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db.session import get_async_db, get_sync_db, SessionLocal
from app.models.supplier import Supplier, SupplierProduct
from app.optimization.constraints import filter_qualified_suppliers
from app.optimization.mcda_scoring import score_supplier_candidate
from app.optimization.sourcing_optimizer import solve_constrained_sourcing
from app.intelligence.risk_engine import haversine_distance_km

router = APIRouter()


class WhatIfSimulationRequest(BaseModel):
    scenario_type: str = Field("price_shock", description="'price_shock' | 'regional_disruption' | 'lead_time_delay'")
    target_supplier_id: Optional[str] = None
    price_change_pct: float = Field(20.0, description="Percentage change in price (e.g. 20.0 for +20%)")
    lead_time_delay_days: int = Field(0, description="Additional days of delay")
    disruption_radius_km: float = Field(100.0, description="Disruption radius for regional disaster")
    demand_quantity: float = Field(2000.0, description="Total units needing allocation")
    target_product_id: Optional[str] = None


class WhatIfSimulationResponse(BaseModel):
    scenario_type: str
    baseline_cost: float
    simulated_cost: float
    expected_savings_or_cost_avoidance: float
    is_no_action: bool
    status: str
    allocations: List[Dict[str, Any]]
    score_breakdown: Dict[str, Any]
    provenance_note: str = "SIMULATED (What-If ephemeral scenario — zero database writes)"


@router.post("/whatif/simulate", response_model=WhatIfSimulationResponse)
async def simulate_whatif_scenario(
    payload: WhatIfSimulationRequest,
    db: AsyncSession = Depends(get_async_db),
):
    """Run an ephemeral OR-Tools optimization simulation without persisting records."""
    sync_db = SessionLocal()
    try:
        # 1. Fetch products & suppliers
        all_suppliers = sync_db.query(Supplier).filter(Supplier.status == "active").all()
        if not all_suppliers:
            return WhatIfSimulationResponse(
                scenario_type=payload.scenario_type,
                baseline_cost=0.0,
                simulated_cost=0.0,
                expected_savings_or_cost_avoidance=0.0,
                is_no_action=True,
                status="no_suppliers",
                allocations=[],
                score_breakdown={}
            )

        target_supp = None
        if payload.target_supplier_id:
            target_supp = next((s for s in all_suppliers if s.id == payload.target_supplier_id), None)
        if not target_supp:
            target_supp = all_suppliers[0]

        # Find primary product
        target_prod_id = payload.target_product_id
        if not target_prod_id and target_supp.supplier_products:
            target_prod_id = target_supp.supplier_products[0].product_id
        elif not target_prod_id:
            all_sps = sync_db.query(SupplierProduct).all()
            target_prod_id = all_sps[0].product_id if all_sps else "PROD-1"

        # Baseline calculation
        baseline_sp = next((sp for sp in target_supp.supplier_products if sp.product_id == target_prod_id), None)
        base_price = baseline_sp.price if baseline_sp else 20.0
        shocked_price = base_price * (1.0 + (payload.price_change_pct / 100.0))
        baseline_cost = payload.demand_quantity * shocked_price

        # Demand order definition
        demand_orders = [
            {
                "po_id": "PO-SIM-1",
                "product_id": target_prod_id,
                "quantity": payload.demand_quantity,
                "baseline_unit_price": shocked_price,
            }
        ]

        # Candidate pool excluding disrupted supplier or suppliers within blast radius
        disrupted_loc = None
        if payload.scenario_type == "regional_disruption":
            disrupted_loc = {"lat": target_supp.lat, "lng": target_supp.lng}

        candidate_pool = []
        for s in all_suppliers:
            if s.id == target_supp.id:
                continue  # Exclude shocked/disrupted supplier
            s_prods = []
            for sp in s.supplier_products:
                if sp.product_id == target_prod_id:
                    s_prods.append({
                        "product_id": sp.product_id,
                        "price": sp.price,
                        "lead_time_days": sp.lead_time_days + (payload.lead_time_delay_days if payload.scenario_type == "lead_time_delay" else 0),
                        "capacity": sp.capacity or (s.capacity * 0.3),
                        "min_order_qty": sp.min_order_qty or 50.0,
                    })
            if s_prods:
                candidate_pool.append({
                    "supplier_id": s.id,
                    "name": s.name,
                    "location": s.location,
                    "lat": s.lat,
                    "lng": s.lng,
                    "status": s.status,
                    "reliability_score": s.reliability_score,
                    "is_existing_partner": s.data_provenance in ["real_pilot", "synthetic"],
                    "products": s_prods,
                    "matched_product": s_prods[0]
                })

        qualified_candidates = filter_qualified_suppliers(
            candidate_suppliers=candidate_pool,
            disrupted_location=disrupted_loc,
            disruption_radius_km=payload.disruption_radius_km if payload.scenario_type == "regional_disruption" else 0.0,
            required_product_id=target_prod_id
        )

        if not qualified_candidates:
            return WhatIfSimulationResponse(
                scenario_type=payload.scenario_type,
                baseline_cost=round(baseline_cost, 2),
                simulated_cost=round(baseline_cost, 2),
                expected_savings_or_cost_avoidance=0.0,
                is_no_action=True,
                status="infeasible_no_backup_capacity",
                allocations=[],
                score_breakdown={}
            )

        # Score candidates
        score_breakdowns = {}
        for cand in qualified_candidates:
            mcda = score_supplier_candidate(
                price=cand["matched_product"]["price"],
                min_price=10.0,
                max_price=50.0,
                lead_time_days=cand["matched_product"]["lead_time_days"],
                min_lead_time=1,
                max_lead_time=30,
                reliability_score=cand["reliability_score"],
                distance_km=500.0,
                min_distance_km=10.0,
                max_distance_km=2000.0
            )
            score_breakdowns[cand["supplier_id"]] = {
                "supplier_name": cand["name"],
                "composite_score": mcda["composite_score"],
                "price": cand["matched_product"]["price"],
                "lead_time_days": cand["matched_product"]["lead_time_days"],
                "reliability_score": cand["reliability_score"],
            }

        # Solve OR-Tools
        opt_res = solve_constrained_sourcing(
            demand_orders=demand_orders,
            candidate_suppliers=qualified_candidates,
            switching_cost_per_new_supplier=400.0,
            risk_penalty_weight=0.50
        )

        savings = baseline_cost - opt_res.get("total_cost", baseline_cost)

        return WhatIfSimulationResponse(
            scenario_type=payload.scenario_type,
            baseline_cost=round(baseline_cost, 2),
            simulated_cost=round(opt_res.get("total_cost", baseline_cost), 2),
            expected_savings_or_cost_avoidance=round(savings, 2),
            is_no_action=opt_res.get("is_no_action", False),
            status=opt_res.get("status", "optimal"),
            allocations=opt_res.get("allocations", []),
            score_breakdown=score_breakdowns
        )
    finally:
        sync_db.close()


class DigitalTwinSimulationRequest(BaseModel):
    scenario_type: str = Field("price_shock", description="e.g. 'price_shock', 'supplier_failure', 'lead_time_increase', 'freight_increase'")
    target_supplier_id: Optional[str] = None
    target_component_id: Optional[str] = None
    magnitude_pct: float = Field(15.0, description="Percentage shock magnitude (e.g. +15% price increase)")
    lead_time_added_days: int = Field(14, description="Additional days of delay")


@router.post("/whatif/digital-twin")
def run_digital_twin_simulation(
    payload: DigitalTwinSimulationRequest,
    db: Session = Depends(get_sync_db),
):
    """Executes a 3-phase deterministic digital twin simulation: CURRENT_STATE -> SCENARIO -> OPTIMIZED_STATE."""
    from app.services.digital_twin_simulator import DigitalTwinSimulator
    simulator = DigitalTwinSimulator(db)
    return simulator.run_simulation(
        scenario_type=payload.scenario_type,
        target_supplier_id=payload.target_supplier_id,
        target_component_id=payload.target_component_id,
        magnitude_pct=payload.magnitude_pct,
        lead_time_added_days=payload.lead_time_added_days,
    )

