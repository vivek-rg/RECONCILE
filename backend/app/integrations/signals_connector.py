from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy import select
from app.integrations.base import BaseConnector, ConnectorStatus
from app.models import ExternalSignal


class ExternalSignalsConnector(BaseConnector):
    """
    Synthetic External Signals Connector.
    Aggregates news feeds, commodity market indices, weather events, and port congestion.
    """

    def __init__(self):
        super().__init__(
            name="Synthetic External Signals Stream (News, Port, Weather, Commodity)",
            connector_type="EXTERNAL_SIGNALS",
            is_simulated=True,
        )

    async def connect(self) -> bool:
        self.is_connected = True
        return True

    async def fetch_raw_data(self, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        return [
            {
                "source": "Market / Commodity",
                "signal_type": "COPPER_PRICE_SPIKE",
                "headline": "LME Copper Cash Contracts Rise 9.2% Due to Mine Stoppages in Chile",
                "raw_payload": {"commodity": "Copper Cathode", "delta_pct": 9.2, "exchange": "LME"},
                "confidence": 0.96,
                "country": "Chile",
            },
            {
                "source": "Port / Logistics",
                "signal_type": "CANAL_TRANSIT_RESTRICTION",
                "headline": "Suez Canal Security Advisory Prompts Cape of Good Hope Re-Routing (+12 Days)",
                "raw_payload": {"affected_lanes": ["Asia-Europe", "Asia-USEC"], "transit_days_added": 12},
                "confidence": 0.91,
                "country": "Egypt",
            },
        ]

    async def health_check(self) -> ConnectorStatus:
        return ConnectorStatus(
            name=self.name,
            type=self.connector_type,
            is_connected=self.is_connected,
            last_sync_at=self.last_sync_at,
            records_synced_total=self.records_synced_total,
            status_message="Active (Listening to synthetic signal feed)",
            is_simulated=True,
        )

    async def sync(self, session) -> Dict[str, Any]:
        raw_signals = await self.fetch_raw_data()
        synced_count = 0

        for raw in raw_signals:
            existing = (
                await session.execute(
                    select(ExternalSignal).where(ExternalSignal.headline == raw["headline"])
                )
            ).scalar_one_or_none()

            if not existing:
                signal = ExternalSignal(
                    source=raw["source"],
                    signal_type=raw["signal_type"],
                    headline=raw["headline"],
                    raw_payload=raw["raw_payload"],
                    confidence=raw["confidence"],
                    country=raw.get("country"),
                    is_processed=False,
                )
                session.add(signal)
                synced_count += 1

        await session.commit()
        self.last_sync_at = datetime.utcnow()
        self.records_synced_total += synced_count
        return {
            "connector": self.name,
            "synced_signals": synced_count,
            "status": "SUCCESS",
            "timestamp": self.last_sync_at.isoformat(),
        }
