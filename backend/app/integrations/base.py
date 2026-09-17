from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime
from pydantic import BaseModel


class ConnectorStatus(BaseModel):
    name: str
    type: str  # 'ERP', 'WMS', 'TMS', 'EXTERNAL_SIGNALS', 'EDI'
    is_connected: bool
    last_sync_at: Optional[datetime] = None
    records_synced_total: int = 0
    status_message: str = "Ready"
    is_simulated: bool = True


class BaseConnector(ABC):
    """Abstract base class for all enterprise and signal connectors."""

    def __init__(self, name: str, connector_type: str, is_simulated: bool = True):
        self.name = name
        self.connector_type = connector_type
        self.is_simulated = is_simulated
        self.last_sync_at: Optional[datetime] = None
        self.records_synced_total: int = 0
        self.is_connected: bool = True

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection or verify interface readiness."""
        pass

    @abstractmethod
    async def fetch_raw_data(self, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Fetch raw unprocessed records from source."""
        pass

    @abstractmethod
    async def health_check(self) -> ConnectorStatus:
        """Return connectivity and synchronization health status."""
        pass

    @abstractmethod
    async def sync(self, session: Any) -> Dict[str, Any]:
        """Execute end-to-end extraction, transformation, and database persistence."""
        pass
