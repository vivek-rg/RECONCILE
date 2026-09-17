import pytest
from app.core.database import AsyncSessionLocal
from app.services.recommendation_service import recommendation_service
from app.services.approval_service import approval_service
from app.services.execution_service import execution_service
from app.schemas.recommendation import GenerateRecommendationRequestSchema
from app.schemas.approval import RecommendationApprovalRequestSchema
from app.schemas.execution import ExecuteRecommendationRequestSchema
from app.models.recommendation import RecommendationStatus
from app.models.execution import ExecutionStatus, ExecutionActionType


@pytest.mark.asyncio
async def test_execution_service_lifecycle():
    async with AsyncSessionLocal() as session:
        # 1. Generate a recommendation
        rec = await recommendation_service.generate_and_persist(
            session,
            GenerateRecommendationRequestSchema(
                scenario_type="PRICE_SHOCK",
                trigger_parameters={
                    "supplier_id": "SUP-001",
                    "price_increase_percentage": 20.0,
                    "product_ids": ["PROD-001"],
                },
                title="Execution Service Test Recommendation",
            ),
        )

        # 2. Approve Recommendation
        await approval_service.approve_recommendation(
            session,
            rec.id,
            RecommendationApprovalRequestSchema(
                reviewer_name="VP of Supply Chain Operations",
                comments="Approved for downstream ERP dispatch.",
            ),
        )

        # 3. Execute Recommendation
        exec_req = ExecuteRecommendationRequestSchema(
            execution_connector="Simulated Enterprise ERP Gateway",
            operator_id="Ops Automation Service",
            auto_sync_inventory=True,
            generate_rfqs=True,
        )
        execution = await execution_service.execute_recommendation(session, rec.id, exec_req)

        assert execution is not None
        assert execution.id is not None
        assert execution.status == ExecutionStatus.COMPLETED
        assert execution.recommendation_id == rec.id
        assert len(execution.items) >= 4

        # Verify action types executed
        action_types = [i.action_type for i in execution.items]
        assert ExecutionActionType.PO_CREATION in action_types
        assert ExecutionActionType.PO_UPDATE in action_types
        assert ExecutionActionType.RFQ_GENERATION in action_types
        assert ExecutionActionType.SHIPMENT_REROUTE in action_types
        assert ExecutionActionType.INVENTORY_REPLENISHMENT in action_types

        # Verify all items completed
        assert all(i.status == ExecutionStatus.COMPLETED for i in execution.items)

        # Check recommendation status transitioned to EXECUTED
        rec_detail = await recommendation_service.get_recommendation_detail(session, rec.id)
        assert rec_detail.status == RecommendationStatus.EXECUTED
