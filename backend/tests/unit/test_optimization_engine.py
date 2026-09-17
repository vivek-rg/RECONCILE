"""Unit tests for Google OR-Tools MILP Supply Chain Optimizer"""
import pytest
from app.core.database import AsyncSessionLocal
from app.engines.optimization.optimizer import supply_chain_optimizer
from app.schemas.optimization import (
    OptimizationRequestSchema,
    ObjectiveWeightsSchema,
    OptimizationConstraintsSchema,
)
from app.models.optimization import OptimizationStatus


@pytest.mark.asyncio
async def test_general_allocation_optimization():
    async with AsyncSessionLocal() as session:
        req = OptimizationRequestSchema(
            scenario_type="GENERAL_OPTIMIZATION",
            product_skus=["MCU-32X-PRO", "PWR-IC-900V"],
            planning_horizon_days=30,
            constraints=OptimizationConstraintsSchema(
                max_supplier_allocation_pct=65.0,
                enforce_moq=True,
            ),
        )
        response = await supply_chain_optimizer.optimize(session, req)
        assert response.status in [OptimizationStatus.OPTIMAL, OptimizationStatus.FEASIBLE]
        assert response.objective_value != 0
        assert len(response.allocations) > 0

        # Verify demand satisfaction
        for sku in ["MCU-32X-PRO", "PWR-IC-900V"]:
            sku_allocs = [a for a in response.allocations if a.product_sku == sku]
            total_alloc_pct = sum(a.recommended_allocation_pct for a in sku_allocs)
            assert 99.0 <= total_alloc_pct <= 101.0  # 100% total allocation

            # Check max allocation constraint (<= 65%)
            for a in sku_allocs:
                assert a.recommended_allocation_pct <= 65.5


@pytest.mark.asyncio
async def test_price_shock_scenario_optimization():
    async with AsyncSessionLocal() as session:
        # Simulate 30% price increase on SUP-001 for MCU-32X-PRO
        req = OptimizationRequestSchema(
            scenario_type="PRICE_SHOCK",
            product_skus=["MCU-32X-PRO"],
            planning_horizon_days=30,
            constraints=OptimizationConstraintsSchema(
                max_supplier_allocation_pct=65.0,
                price_overrides={"SUP-001": {"MCU-32X-PRO": 25.00}},  # High price shock
            ),
        )
        response = await supply_chain_optimizer.optimize(session, req)
        assert response.status in [OptimizationStatus.OPTIMAL, OptimizationStatus.FEASIBLE]
        
        # Optimizer should reduce SUP-001 allocation in favor of lower-cost alternatives
        sup1_alloc = next((a for a in response.allocations if a.supplier_code == "SUP-001"), None)
        alt_allocs = [a for a in response.allocations if a.supplier_code != "SUP-001" and a.is_active_in_solution]
        
        assert len(alt_allocs) > 0  # Active secondary suppliers allocated
        assert response.comparison.cost_savings_usd != 0


@pytest.mark.asyncio
async def test_disruption_scenario_optimization():
    async with AsyncSessionLocal() as session:
        # Disruption: Exclude SUP-001 completely
        req = OptimizationRequestSchema(
            scenario_type="DISRUPTION",
            product_skus=["MCU-32X-PRO"],
            planning_horizon_days=30,
            constraints=OptimizationConstraintsSchema(
                disrupted_supplier_codes=["SUP-001"],
                max_supplier_allocation_pct=100.0,
            ),
        )
        response = await supply_chain_optimizer.optimize(session, req)
        assert response.status in [OptimizationStatus.OPTIMAL, OptimizationStatus.FEASIBLE]

        # SUP-001 should have 0 allocation
        sup1_alloc = next((a for a in response.allocations if a.supplier_code == "SUP-001"), None)
        assert sup1_alloc is None or sup1_alloc.recommended_quantity == 0

        # Secondary vendors must cover 100% of demand
        active_allocs = [a for a in response.allocations if a.recommended_quantity > 0]
        total_pct = sum(a.recommended_allocation_pct for a in active_allocs)
        assert 99.0 <= total_pct <= 101.0
