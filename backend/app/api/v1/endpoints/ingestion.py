from typing import List, Dict, Any
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.ingestion import (
    IngestionResponseSchema,
    RawEventIngestSchema,
)
from app.integrations.base import ConnectorStatus
from app.integrations.manager import connector_manager
from app.services.ingestion import ingestion_service

router = APIRouter()


@router.get("/connectors/status", response_model=List[ConnectorStatus], tags=["Data Integration & Connectors"])
async def get_connector_statuses():
    """Retrieve connectivity health and synchronization status across all enterprise and signal connectors."""
    return await connector_manager.get_all_statuses()


@router.post("/connectors/sync/{connector_name}", tags=["Data Integration & Connectors"])
async def trigger_connector_sync(
    connector_name: str,
    db: AsyncSession = Depends(get_db),
):
    """Trigger synchronous extraction, transformation, and normalization from an enterprise connector."""
    try:
        result = await connector_manager.sync_connector(connector_name, db)
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Sync failed: {str(e)}")


@router.post("/ingest/csv/suppliers", response_model=IngestionResponseSchema, tags=["Data Ingestion & Normalization"])
async def upload_supplier_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Ingest, cleanse, and normalize supplier master catalog from uploaded CSV file."""
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")
    
    contents = (await file.read()).decode("utf-8")
    return await ingestion_service.ingest_csv_suppliers(db, contents)


@router.post("/ingest/json/prices", response_model=IngestionResponseSchema, tags=["Data Ingestion & Normalization"])
async def upload_price_matrix_json(
    payload: List[Dict[str, Any]],
    db: AsyncSession = Depends(get_db),
):
    """Ingest JSON pricing matrix with automatic currency conversion and outlier normalization."""
    return await ingestion_service.ingest_json_prices(db, payload)


@router.post("/ingest/webhook", tags=["Data Ingestion & Normalization"])
async def receive_webhook_event(
    event: RawEventIngestSchema,
    db: AsyncSession = Depends(get_db),
):
    """Real-time webhook ingestion endpoint for external market, port, or disruption signals."""
    signal = await ingestion_service.ingest_webhook_event(db, event.model_dump())
    return {
        "status": "INGESTED",
        "signal_id": signal.id,
        "headline": signal.headline,
        "source": signal.source,
        "confidence": signal.confidence,
        "is_processed": signal.is_processed,
    }
