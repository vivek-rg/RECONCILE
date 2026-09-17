import uuid
import random
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.recommendation import (
    Recommendation,
    RecommendationStatus,
)
from app.models.execution import (
    Execution,
    ExecutionItem,
    ExecutionActionType,
    ExecutionStatus,
)
from app.models.order import PurchaseOrder, PurchaseOrderItem, OrderStatus
from app.models.inventory import Inventory
from app.models.supplier import Supplier
from app.models.product import Product
from app.models.audit import AuditLog, AuditAction
from app.schemas.execution import (
    ExecuteRecommendationRequestSchema,
    ExecutionSchema,
    ExecutionListSummarySchema,
    ExecutionItemSchema,
)


class ExecutionService:
    """
    Simulated Enterprise Execution & Downstream Orchestration Service.
    Transforms optimized decisions into concrete downstream transactions:
    - ERP PO Creation & Modification
    - Secondary Supplier RFQs
    - TMS Shipment Rerouting & Expedited Logistics
    - WMS Safety Stock & Reorder Point Synchronization
    """

    async def execute_recommendation(
        self,
        session: AsyncSession,
        recommendation_id: str,
        req: ExecuteRecommendationRequestSchema,
    ) -> ExecutionSchema:
        """Execute approved recommendation into downstream ERP/WMS/TMS systems."""
        # 1. Fetch Recommendation
        rec_stmt = (
            select(Recommendation)
            .where(Recommendation.id == recommendation_id)
            .options(selectinload(Recommendation.alternatives))
        )
        rec_res = await session.execute(rec_stmt)
        rec = rec_res.scalar_one_or_none()
        if not rec:
            raise ValueError(f"Recommendation with ID '{recommendation_id}' not found.")

        # Check eligibility: Allow APPROVED or AUTO_ELIGIBLE recommendations
        if rec.status not in [RecommendationStatus.APPROVED, RecommendationStatus.PROPOSED]:
            if rec.status == RecommendationStatus.EXECUTED:
                raise ValueError(f"Recommendation '{recommendation_id}' has already been EXECUTED.")
            if rec.status == RecommendationStatus.REJECTED:
                raise ValueError(f"Cannot execute REJECTED recommendation '{recommendation_id}'.")

        execution_id = str(uuid.uuid4())
        started_at = datetime.utcnow()

        executed_items: List[ExecutionItem] = []

        # Find available suppliers and products in DB for realistic downstream simulation
        suppliers_res = await session.execute(select(Supplier).limit(5))
        all_suppliers = suppliers_res.scalars().all()
        secondary_supplier = all_suppliers[1] if len(all_suppliers) > 1 else all_suppliers[0]

        products_res = await session.execute(select(Product).limit(3))
        active_products = products_res.scalars().all()
        primary_prod = active_products[0] if active_products else None

        # ----------------------------------------------------
        # Action 1: ERP Purchase Order Creation (Reallocated Volume)
        # ----------------------------------------------------
        po_number = f"PO-2026-AUTO-{random.randint(10000, 99999)}"
        reallocated_qty = 1500
        unit_cost = primary_prod.standard_cost if primary_prod else 50.0
        total_po_val = round(reallocated_qty * unit_cost, 2)

        new_po = PurchaseOrder(
            id=str(uuid.uuid4()),
            po_number=po_number,
            supplier_id=secondary_supplier.id,
            status=OrderStatus.SUBMITTED,
            order_date=date.today(),
            expected_delivery_date=date.today() + timedelta(days=14),
            currency="USD",
            total_amount=total_po_val,
            notes=f"Autonomous Reallocation PO triggered by RECONCILE (Rec ID: {recommendation_id[:8]})",
        )
        if primary_prod:
            po_item = PurchaseOrderItem(
                id=str(uuid.uuid4()),
                order_id=new_po.id,
                product_id=primary_prod.id,
                quantity_ordered=reallocated_qty,
                quantity_received=0,
                unit_price=unit_cost,
                total_price=total_po_val,
            )
            new_po.items.append(po_item)
        session.add(new_po)

        item_po_create = ExecutionItem(
            id=str(uuid.uuid4()),
            execution_id=execution_id,
            action_type=ExecutionActionType.PO_CREATION,
            target_entity_type="PURCHASE_ORDER",
            target_entity_id=new_po.id,
            action_payload={
                "po_number": po_number,
                "supplier_id": secondary_supplier.id,
                "supplier_name": secondary_supplier.name,
                "quantity": reallocated_qty,
                "total_amount_usd": total_po_val,
                "lead_time_days": 14,
            },
            response_payload={
                "status": "ERP_ACCEPTED",
                "erp_system": "Simulated SAP S/4HANA",
                "transaction_code": "ME21N",
                "po_document_id": po_number,
                "confirmation_timestamp": datetime.utcnow().isoformat(),
            },
            status=ExecutionStatus.COMPLETED,
        )
        executed_items.append(item_po_create)

        # ----------------------------------------------------
        # Action 2: ERP Existing PO Quantity Adjustment / Split
        # ----------------------------------------------------
        existing_pos_res = await session.execute(
            select(PurchaseOrder)
            .where(PurchaseOrder.status == OrderStatus.SUBMITTED)
            .limit(1)
        )
        existing_po = existing_pos_res.scalar_one_or_none()
        if existing_po:
            existing_po.notes = (existing_po.notes or "") + f" | Adjusted -{reallocated_qty} units by RECONCILE."
            target_po_id = existing_po.id
            target_po_num = existing_po.po_number
        else:
            target_po_id = "PO-2026-1001"
            target_po_num = "PO-2026-1001"

        item_po_update = ExecutionItem(
            id=str(uuid.uuid4()),
            execution_id=execution_id,
            action_type=ExecutionActionType.PO_UPDATE,
            target_entity_type="PURCHASE_ORDER",
            target_entity_id=target_po_id,
            action_payload={
                "po_number": target_po_num,
                "action": "DECREMENT_QUANTITY",
                "decrement_units": reallocated_qty,
            },
            response_payload={
                "status": "MODIFICATION_CONFIRMED",
                "erp_system": "Simulated SAP S/4HANA",
                "transaction_code": "ME22N",
                "po_document_id": target_po_num,
            },
            status=ExecutionStatus.COMPLETED,
        )
        executed_items.append(item_po_update)

        # ----------------------------------------------------
        # Action 3: RFQ Package Generation for Secondary Vendors
        # ----------------------------------------------------
        if req.generate_rfqs:
            rfq_code = f"RFQ-2026-{uuid.uuid4().hex[:6].upper()}"
            item_rfq = ExecutionItem(
                id=str(uuid.uuid4()),
                execution_id=execution_id,
                action_type=ExecutionActionType.RFQ_GENERATION,
                target_entity_type="RFQ_PACKAGE",
                target_entity_id=rfq_code,
                action_payload={
                    "rfq_code": rfq_code,
                    "target_volume_annual": 25000,
                    "target_lead_time_days": 12,
                    "invited_suppliers": [s.name for s in all_suppliers[:3]],
                },
                response_payload={
                    "status": "DISPATCHED_TO_PORTAL",
                    "vendor_portal": "Simulated Coupa / Ariba Network",
                    "rfq_id": rfq_code,
                    "bids_due_date": (date.today() + timedelta(days=7)).isoformat(),
                },
                status=ExecutionStatus.COMPLETED,
            )
            executed_items.append(item_rfq)

        # ----------------------------------------------------
        # Action 4: TMS Shipment Rerouting & Priority Expediting
        # ----------------------------------------------------
        tracking_id = f"TRK-TMS-{uuid.uuid4().hex[:8].upper()}"
        item_tms = ExecutionItem(
            id=str(uuid.uuid4()),
            execution_id=execution_id,
            action_type=ExecutionActionType.SHIPMENT_REROUTE,
            target_entity_type="SHIPMENT",
            target_entity_id=tracking_id,
            action_payload={
                "tracking_number": tracking_id,
                "previous_corridor": "Trans-Pacific Standard Ocean",
                "new_corridor": "Direct Air Expedited (Taiwan -> LAX)",
                "transit_time_reduction_days": 16,
            },
            response_payload={
                "status": "CARRIER_BOOKED",
                "tms_gateway": "Simulated Manhattan TMS",
                "flight_waybill": f"AWB-{random.randint(100, 999)}-{random.randint(10000000, 99999999)}",
                "estimated_arrival": (date.today() + timedelta(days=3)).isoformat(),
            },
            status=ExecutionStatus.COMPLETED,
        )
        executed_items.append(item_tms)

        # ----------------------------------------------------
        # Action 5: WMS Dynamic Safety Stock & ROP Calibration
        # ----------------------------------------------------
        if req.auto_sync_inventory and primary_prod:
            inv_res = await session.execute(
                select(Inventory).where(Inventory.product_id == primary_prod.id).limit(1)
            )
            inv = inv_res.scalar_one_or_none()
            if inv:
                # Dynamically boost safety stock by 15% to absorb shock
                inv.safety_stock = int(inv.safety_stock * 1.15)
                inv.reorder_point = int(inv.reorder_point * 1.15)

            item_wms = ExecutionItem(
                id=str(uuid.uuid4()),
                execution_id=execution_id,
                action_type=ExecutionActionType.INVENTORY_REPLENISHMENT,
                target_entity_type="INVENTORY_BUFFER",
                target_entity_id=primary_prod.sku,
                action_payload={
                    "sku": primary_prod.sku,
                    "adjustment": "SAFETY_STOCK_SURGE_BUFFER_UPDATE",
                    "adjusted_safety_stock": inv.safety_stock if inv else 1000,
                },
                response_payload={
                    "status": "WMS_SYNCHRONIZED",
                    "wms_system": "Simulated Blue Yonder WMS",
                    "location": "LOC-WH-NA01",
                    "sync_timestamp": datetime.utcnow().isoformat(),
                },
                status=ExecutionStatus.COMPLETED,
            )
            executed_items.append(item_wms)

        # 3. Finalize and Add Execution Batch Record
        execution = Execution(
            id=execution_id,
            recommendation_id=recommendation_id,
            status=ExecutionStatus.COMPLETED,
            execution_connector=req.execution_connector,
            summary=f"Automated Enterprise Execution for '{rec.title}' via {req.execution_connector}",
            started_at=started_at,
            completed_at=datetime.utcnow(),
            items=executed_items,
        )
        session.add(execution)

        # Update Recommendation Status
        rec.status = RecommendationStatus.EXECUTED

        # 4. Write Audit Log
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action=AuditAction.EXECUTION_COMPLETED,
            actor_type=f"USER:{req.operator_id}",
            actor_id=req.operator_id,
            entity_type="EXECUTION",
            entity_id=execution_id,
            summary=f"Simulated enterprise execution completed for '{rec.title}'. {len(executed_items)} downstream transactions executed.",
            state_before={"recommendation_status": RecommendationStatus.APPROVED.value},
            state_after={"recommendation_status": RecommendationStatus.EXECUTED.value, "execution_status": "COMPLETED"},
            metadata_json={
                "recommendation_id": recommendation_id,
                "execution_id": execution_id,
                "actions_executed": [i.action_type.value for i in executed_items],
                "po_created": po_number,
                "savings": rec.estimated_savings,
            },
        )
        session.add(audit)
        await session.commit()

        return await self.get_execution_detail(session, execution_id)

    async def list_executions(
        self, session: AsyncSession, limit: int = 50
    ) -> List[ExecutionListSummarySchema]:
        """Fetch summary of all historical executions."""
        stmt = (
            select(Execution)
            .options(selectinload(Execution.items))
            .order_by(Execution.created_at.desc())
            .limit(limit)
        )
        res = await session.execute(stmt)
        executions = res.scalars().all()

        summaries = []
        for e in executions:
            total_items = len(e.items)
            completed_items = sum(1 for i in e.items if i.status == ExecutionStatus.COMPLETED)
            summaries.append(
                ExecutionListSummarySchema(
                    id=e.id,
                    recommendation_id=e.recommendation_id,
                    status=e.status,
                    execution_connector=e.execution_connector,
                    summary=e.summary,
                    total_actions=total_items,
                    completed_actions=completed_items,
                    started_at=e.started_at,
                    completed_at=e.completed_at,
                )
            )
        return summaries

    async def get_execution_detail(
        self, session: AsyncSession, execution_id: str
    ) -> Optional[ExecutionSchema]:
        """Fetch complete execution trace including all items and response payloads."""
        stmt = (
            select(Execution)
            .where(Execution.id == execution_id)
            .options(selectinload(Execution.items))
        )
        res = await session.execute(stmt)
        e = res.scalar_one_or_none()
        if not e:
            return None

        item_schemas = [
            ExecutionItemSchema(
                id=i.id,
                action_type=i.action_type,
                target_entity_type=i.target_entity_type,
                target_entity_id=i.target_entity_id,
                action_payload=i.action_payload or {},
                response_payload=i.response_payload or {},
                status=i.status,
                created_at=i.created_at,
                updated_at=i.updated_at,
            )
            for i in e.items
        ]

        return ExecutionSchema(
            id=e.id,
            recommendation_id=e.recommendation_id,
            approval_id=e.approval_id,
            status=e.status,
            execution_connector=e.execution_connector,
            summary=e.summary,
            started_at=e.started_at,
            completed_at=e.completed_at,
            error_message=e.error_message,
            items=item_schemas,
            created_at=e.created_at,
        )


execution_service = ExecutionService()
