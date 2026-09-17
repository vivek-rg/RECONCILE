from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.optimization import OptimizationRun, OptimizationResult
from app.schemas.optimization import (
    OptimizationRequestSchema,
    OptimizationRunResponseSchema,
    StrategyComparisonSchema,
    StrategyComparisonMetricsSchema,
    SupplierAllocationItemSchema,
)
from app.engines.optimization.optimizer import supply_chain_optimizer

router = APIRouter()


@router.post("/optimization/solve", response_model=OptimizationRunResponseSchema, tags=["Optimization Engine (OR-Tools)"])
async def solve_optimization(
    request: OptimizationRequestSchema,
    db: AsyncSession = Depends(get_db),
):
    """Execute Google OR-Tools multi-objective Mixed-Integer Linear Program (MILP) supplier order allocation."""
    try:
        return await supply_chain_optimizer.optimize(db, request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Optimization solver error: {str(e)}")


@router.post("/optimization/scenarios/compare", response_model=StrategyComparisonSchema, tags=["Optimization Engine (OR-Tools)"])
async def compare_optimization_scenarios(
    request: OptimizationRequestSchema,
    db: AsyncSession = Depends(get_db),
):
    """Run allocation optimization and return side-by-side CURRENT STRATEGY vs OPTIMIZED STRATEGY scorecard."""
    try:
        response = await supply_chain_optimizer.optimize(db, request)
        return response.comparison
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/optimization/runs", response_model=List[OptimizationRunResponseSchema], tags=["Optimization Engine (OR-Tools)"])
async def list_optimization_runs(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List historical optimization solver runs with cost savings and risk reduction metrics."""
    stmt = (
        select(OptimizationRun)
        .options(
            selectinload(OptimizationRun.results).selectinload(OptimizationResult.supplier),
            selectinload(OptimizationRun.results).selectinload(OptimizationResult.product),
        )
        .order_by(OptimizationRun.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    runs = result.scalars().all()

    response_list = []
    for r in runs:
        alloc_items = [
            SupplierAllocationItemSchema(
                supplier_id=res.supplier_id,
                supplier_code=res.supplier.code if res.supplier else "N/A",
                supplier_name=res.supplier.name if res.supplier else "N/A",
                product_sku=res.product.sku if res.product else "N/A",
                product_name=res.product.name if res.product else "N/A",
                current_allocation_pct=res.current_allocation_pct,
                recommended_allocation_pct=res.recommended_allocation_pct,
                current_quantity=res.current_quantity,
                recommended_quantity=res.recommended_quantity,
                unit_cost_usd=res.unit_cost,
                total_cost_usd=res.total_allocated_cost,
                lead_time_days=res.lead_time_days,
                supplier_risk_score=res.supplier_risk_score,
                is_active_in_solution=res.recommended_quantity > 0,
            )
            for res in r.results
        ]

        comparison = StrategyComparisonSchema(
            current_strategy=StrategyComparisonMetricsSchema(
                total_cost_usd=r.baseline_total_cost,
                total_volume_units=sum(a.recommended_quantity for a in alloc_items),
                weighted_average_risk_score=r.baseline_risk_score,
                weighted_average_lead_time_days=r.baseline_avg_lead_time_days,
                weighted_average_reliability_pct=92.0,
                active_suppliers_count=len({a.supplier_id for a in alloc_items if a.current_quantity > 0}),
            ),
            optimized_strategy=StrategyComparisonMetricsSchema(
                total_cost_usd=r.optimized_total_cost,
                total_volume_units=sum(a.recommended_quantity for a in alloc_items),
                weighted_average_risk_score=r.optimized_risk_score,
                weighted_average_lead_time_days=r.optimized_avg_lead_time_days,
                weighted_average_reliability_pct=96.0,
                active_suppliers_count=len({a.supplier_id for a in alloc_items if a.recommended_quantity > 0}),
            ),
            cost_savings_usd=r.cost_savings,
            cost_savings_pct=r.cost_savings_pct,
            risk_reduction_points=round(r.baseline_risk_score - r.optimized_risk_score, 1),
            risk_reduction_pct=r.risk_reduction_pct,
            lead_time_delta_days=round(r.optimized_avg_lead_time_days - r.baseline_avg_lead_time_days, 1),
            summary_verdict=f"Solved {r.scenario_type}: ${r.cost_savings:,.2f} savings with {r.risk_reduction_pct:.1f}% risk reduction.",
        )

        response_list.append(
            OptimizationRunResponseSchema(
                run_id=r.id,
                scenario_type=r.scenario_type,
                status=r.status,
                solver_name=r.solver_name,
                solve_time_ms=r.solve_time_ms,
                objective_value=r.objective_value,
                comparison=comparison,
                allocations=alloc_items,
                constraints_summary=r.constraints_summary or {},
                created_at=r.created_at,
            )
        )
    return response_list


@router.get("/optimization/runs/{run_id}", response_model=OptimizationRunResponseSchema, tags=["Optimization Engine (OR-Tools)"])
async def get_optimization_run_detail(
    run_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve detailed allocation result for a specific optimization run."""
    stmt = (
        select(OptimizationRun)
        .where(OptimizationRun.id == run_id)
        .options(
            selectinload(OptimizationRun.results).selectinload(OptimizationResult.supplier),
            selectinload(OptimizationRun.results).selectinload(OptimizationResult.product),
        )
    )
    result = await db.execute(stmt)
    r = result.scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Optimization run '{run_id}' not found.")

    alloc_items = [
        SupplierAllocationItemSchema(
            supplier_id=res.supplier_id,
            supplier_code=res.supplier.code if res.supplier else "N/A",
            supplier_name=res.supplier.name if res.supplier else "N/A",
            product_sku=res.product.sku if res.product else "N/A",
            product_name=res.product.name if res.product else "N/A",
            current_allocation_pct=res.current_allocation_pct,
            recommended_allocation_pct=res.recommended_allocation_pct,
            current_quantity=res.current_quantity,
            recommended_quantity=res.recommended_quantity,
            unit_cost_usd=res.unit_cost,
            total_cost_usd=res.total_allocated_cost,
            lead_time_days=res.lead_time_days,
            supplier_risk_score=res.supplier_risk_score,
            is_active_in_solution=res.recommended_quantity > 0,
        )
        for res in r.results
    ]

    comparison = StrategyComparisonSchema(
        current_strategy=StrategyComparisonMetricsSchema(
            total_cost_usd=r.baseline_total_cost,
            total_volume_units=sum(a.recommended_quantity for a in alloc_items),
            weighted_average_risk_score=r.baseline_risk_score,
            weighted_average_lead_time_days=r.baseline_avg_lead_time_days,
            weighted_average_reliability_pct=92.0,
            active_suppliers_count=len({a.supplier_id for a in alloc_items if a.current_quantity > 0}),
        ),
        optimized_strategy=StrategyComparisonMetricsSchema(
            total_cost_usd=r.optimized_total_cost,
            total_volume_units=sum(a.recommended_quantity for a in alloc_items),
            weighted_average_risk_score=r.optimized_risk_score,
            weighted_average_lead_time_days=r.optimized_avg_lead_time_days,
            weighted_average_reliability_pct=96.0,
            active_suppliers_count=len({a.supplier_id for a in alloc_items if a.recommended_quantity > 0}),
        ),
        cost_savings_usd=r.cost_savings,
        cost_savings_pct=r.cost_savings_pct,
        risk_reduction_points=round(r.baseline_risk_score - r.optimized_risk_score, 1),
        risk_reduction_pct=r.risk_reduction_pct,
        lead_time_delta_days=round(r.optimized_avg_lead_time_days - r.baseline_avg_lead_time_days, 1),
        summary_verdict=f"Solved {r.scenario_type}: ${r.cost_savings:,.2f} savings with {r.risk_reduction_pct:.1f}% risk reduction.",
    )

    return OptimizationRunResponseSchema(
        run_id=r.id,
        scenario_type=r.scenario_type,
        status=r.status,
        solver_name=r.solver_name,
        solve_time_ms=r.solve_time_ms,
        objective_value=r.objective_value,
        comparison=comparison,
        allocations=alloc_items,
        constraints_summary=r.constraints_summary or {},
        created_at=r.created_at,
    )
