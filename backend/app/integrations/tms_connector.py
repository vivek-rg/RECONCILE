from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy import select
from app.integrations.base import BaseConnector, ConnectorStatus
from app.models import PurchaseOrder, Shipment, ShipmentStatus


class SimulatedTMSConnector(BaseConnector):
    """
    Simulated Transportation Management System (TMS) Connector (e.g. FourKites / project44 / Flexport).
    Ingests live carrier tracking, ocean freight status, and port dwell times.
    """

    def __init__(self):
        super().__init__(
            name="Simulated TMS Connector (FourKites / project44)",
            connector_type="TMS",
            is_simulated=True,
        )

    async def connect(self) -> bool:
        self.is_connected = True
        return True

    async def fetch_raw_data(self, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        now = datetime.utcnow()
        return [
            {
                "tracking_number": "TRK-EXP-99201",
                "po_number": "PO-2026-1002",
                "carrier": "Maersk Ocean Freight",
                "status": "CUSTOMS_CLEARANCE",
                "current_port": "Port of Los Angeles",
                "delay_hours": 36,
                "estimated_arrival": (now + timedelta(days=3)).isoformat(),
            },
            {
                "tracking_number": "TRK-AIR-44120",
                "po_number": "PO-2026-1004",
                "carrier": "DHL Global Forwarding",
                "status": "IN_TRANSIT",
                "current_port": "Frankfurt Airport (FRA)",
                "delay_hours": 0,
                "estimated_arrival": (now + timedelta(days=1)).isoformat(),
            },
        ]

    async def health_check(self) -> ConnectorStatus:
        return ConnectorStatus(
            name=self.name,
            type=self.connector_type,
            is_connected=self.is_connected,
            last_sync_at=self.last_sync_at,
            records_synced_total=self.records_synced_total,
            status_message="Connected (Simulated Global Freight Telemetry)",
            is_simulated=True,
        )

    async def sync(self, session) -> Dict[str, Any]:
        raw_shipments = await self.fetch_raw_data()
        synced_count = 0

        for raw in raw_shipments:
            po_res = await session.execute(
                select(PurchaseOrder).where(PurchaseOrder.po_number == raw["po_number"])
            )
            po = po_res.scalar_one_or_none()
            if not po:
                continue

            existing_shipment = (
                await session.execute(
                    select(Shipment).where(Shipment.tracking_number == raw["tracking_number"])
                )
            ).scalar_one_or_none()

            if not existing_shipment:
                shipment = Shipment(
                    tracking_number=raw["tracking_number"],
                    order_id=po.id,
                    carrier=raw["carrier"],
                    status=ShipmentStatus.CUSTOMS_CLEARANCE if raw["status"] == "CUSTOMS_CLEARANCE" else ShipmentStatus.DISPATCHED,
                    current_port_or_checkpoint=raw["current_port"],
                    delay_hours=raw["delay_hours"],
                    estimated_arrival=datetime.fromisoformat(raw["estimated_arrival"]),
                    shipped_at=datetime.utcnow() - timedelta(days=5),
                )
                session.add(shipment)
                synced_count += 1

        await session.commit()
        self.last_sync_at = datetime.utcnow()
        self.records_synced_total += synced_count
        return {
            "connector": self.name,
            "synced_shipments": synced_count,
            "status": "SUCCESS",
            "timestamp": self.last_sync_at.isoformat(),
        }
