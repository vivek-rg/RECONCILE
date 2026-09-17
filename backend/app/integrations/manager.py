from typing import Dict, List, Optional
from app.integrations.base import BaseConnector, ConnectorStatus
from app.integrations.erp_connector import SimulatedERPConnector
from app.integrations.wms_connector import SimulatedWMSConnector
from app.integrations.tms_connector import SimulatedTMSConnector
from app.integrations.signals_connector import ExternalSignalsConnector


class ConnectorManager:
    """Registry and orchestrator for all internal & external data connectors."""

    def __init__(self):
        self._connectors: Dict[str, BaseConnector] = {
            "erp": SimulatedERPConnector(),
            "wms": SimulatedWMSConnector(),
            "tms": SimulatedTMSConnector(),
            "signals": ExternalSignalsConnector(),
        }

    def get_connector(self, key: str) -> Optional[BaseConnector]:
        return self._connectors.get(key.lower())

    def list_connectors(self) -> List[BaseConnector]:
        return list(self._connectors.values())

    async def get_all_statuses(self) -> List[ConnectorStatus]:
        statuses = []
        for conn in self._connectors.values():
            status = await conn.health_check()
            statuses.append(status)
        return statuses

    async def sync_connector(self, key: str, session) -> Dict:
        conn = self.get_connector(key)
        if not conn:
            raise ValueError(f"Connector '{key}' not found. Available: {list(self._connectors.keys())}")
        return await conn.sync(session)


connector_manager = ConnectorManager()
