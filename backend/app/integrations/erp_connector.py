import uuid
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy import select
from app.integrations.base import BaseConnector, ConnectorStatus
from app.models import Supplier, Product, PurchaseOrder, PurchaseOrderItem, OrderStatus


class SimulatedERPConnector(BaseConnector):
    """
    Simulated Enterprise Resource Planning (ERP) Connector (e.g. SAP S/4HANA / Oracle NetSuite).
    Extracts Purchase Orders, Master PO status updates, and supplier billing changes.
    """

    def __init__(self):
        super().__init__(
            name="Simulated ERP Connector (SAP / Oracle)",
            connector_type="ERP",
            is_simulated=True,
        )

    async def connect(self) -> bool:
        self.is_connected = True
        return True

    async def fetch_raw_data(self, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        # Simulated ERP Purchase Order Extraction Batch
        today = date.today()
        return [
            {
                "erp_po_id": f"ERP-PO-{1000 + i}",
                "supplier_code": f"SUP-{str(i).zfill(3)}",
                "status": "CONFIRMED",
                "order_date": (today - timedelta(days=2)).isoformat(),
                "expected_delivery": (today + timedelta(days=14)).isoformat(),
                "currency": "USD",
                "line_items": [
                    {"sku": "MCU-32X-PRO", "quantity": 1200, "unit_price": 14.50},
                    {"sku": "PWR-IC-900V", "quantity": 3000, "unit_price": 6.80},
                ],
            }
            for i in range(1, 4)
        ]

    async def health_check(self) -> ConnectorStatus:
        return ConnectorStatus(
            name=self.name,
            type=self.connector_type,
            is_connected=self.is_connected,
            last_sync_at=self.last_sync_at,
            records_synced_total=self.records_synced_total,
            status_message="Connected (Simulated SAP/Oracle ERP Interface)",
            is_simulated=True,
        )

    async def sync(self, session) -> Dict[str, Any]:
        raw_pos = await self.fetch_raw_data()
        synced_count = 0

        for raw in raw_pos:
            sup_res = await session.execute(
                select(Supplier).where(Supplier.code == raw["supplier_code"])
            )
            supplier = sup_res.scalar_one_or_none()
            if not supplier:
                continue

            existing_po = (
                await session.execute(
                    select(PurchaseOrder).where(PurchaseOrder.po_number == raw["erp_po_id"])
                )
            ).scalar_one_or_none()

            if not existing_po:
                po = PurchaseOrder(
                    po_number=raw["erp_po_id"],
                    supplier_id=supplier.id,
                    status=OrderStatus.CONFIRMED,
                    order_date=date.fromisoformat(raw["order_date"]),
                    expected_delivery_date=date.fromisoformat(raw["expected_delivery"]),
                    currency=raw["currency"],
                    total_amount=0.0,
                    notes="Ingested via Simulated ERP Connector.",
                )
                total_val = 0.0
                for item in raw["line_items"]:
                    prod_res = await session.execute(
                        select(Product).where(Product.sku == item["sku"])
                    )
                    product = prod_res.scalar_one_or_none()
                    if product:
                        line_cost = item["quantity"] * item["unit_price"]
                        total_val += line_cost
                        po_item = PurchaseOrderItem(
                            order=po,
                            product_id=product.id,
                            quantity_ordered=item["quantity"],
                            unit_price=item["unit_price"],
                            total_price=line_cost,
                        )
                        po.items.append(po_item)
                po.total_amount = total_val
                session.add(po)
                synced_count += 1

        await session.commit()
        self.last_sync_at = datetime.utcnow()
        self.records_synced_total += synced_count
        return {
            "connector": self.name,
            "synced_records": synced_count,
            "status": "SUCCESS",
            "timestamp": self.last_sync_at.isoformat(),
        }
