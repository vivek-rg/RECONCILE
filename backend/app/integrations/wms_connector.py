from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy import select
from app.integrations.base import BaseConnector, ConnectorStatus
from app.models import Product, Location, Inventory


class SimulatedWMSConnector(BaseConnector):
    """
    Simulated Warehouse Management System (WMS) Connector (e.g. Manhattan Associates / Blue Yonder).
    Extracts real-time inventory counts, reserved quantities, and stock movements.
    """

    def __init__(self):
        super().__init__(
            name="Simulated WMS Connector (Manhattan / Blue Yonder)",
            connector_type="WMS",
            is_simulated=True,
        )

    async def connect(self) -> bool:
        self.is_connected = True
        return True

    async def fetch_raw_data(self, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        return [
            {
                "sku": "MCU-32X-PRO",
                "location_code": "LOC-WH-NA01",
                "on_hand": 4200,
                "reserved": 650,
                "in_transit_receipts": 1200,
            },
            {
                "sku": "CELL-21700-50E",
                "location_code": "LOC-WH-NA01",
                "on_hand": 26500,
                "reserved": 4200,
                "in_transit_receipts": 15000,
            },
        ]

    async def health_check(self) -> ConnectorStatus:
        return ConnectorStatus(
            name=self.name,
            type=self.connector_type,
            is_connected=self.is_connected,
            last_sync_at=self.last_sync_at,
            records_synced_total=self.records_synced_total,
            status_message="Connected (Simulated Warehouse Telemetry)",
            is_simulated=True,
        )

    async def sync(self, session) -> Dict[str, Any]:
        raw_inv = await self.fetch_raw_data()
        updated_count = 0

        for item in raw_inv:
            prod_res = await session.execute(
                select(Product).where(Product.sku == item["sku"])
            )
            product = prod_res.scalar_one_or_none()
            loc_res = await session.execute(
                select(Location).where(Location.code == item["location_code"])
            )
            location = loc_res.scalar_one_or_none()

            if product and location:
                inv_res = await session.execute(
                    select(Inventory).where(
                        Inventory.product_id == product.id,
                        Inventory.location_id == location.id,
                    )
                )
                inv = inv_res.scalar_one_or_none()
                if inv:
                    inv.quantity_on_hand = item["on_hand"]
                    inv.quantity_reserved = item["reserved"]
                    inv.available_quantity = item["on_hand"] - item["reserved"]
                    inv.quantity_on_order = item["in_transit_receipts"]
                    inv.days_of_supply = round((inv.available_quantity / max(1, (product.target_inventory / 30))), 1)
                    updated_count += 1

        await session.commit()
        self.last_sync_at = datetime.utcnow()
        self.records_synced_total += updated_count
        return {
            "connector": self.name,
            "updated_inventory_records": updated_count,
            "status": "SUCCESS",
            "timestamp": self.last_sync_at.isoformat(),
        }
