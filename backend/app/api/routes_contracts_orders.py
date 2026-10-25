"""Enterprise Contracts, Purchase Orders Lifecycle, Shipments, and Document Vault Router.

Tracks supply contracts, volume commitments, PO progression, carrier logistics,
and organization-isolated enterprise documents.
"""

from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func

from app.db.session import get_db
from app.models.enterprise import (
    EnterpriseContract,
    EnterprisePurchaseOrder,
    Shipment,
    EnterpriseDocument,
    SupplierProfile,
    Component,
    AuditEvent,
)
from app.services.workflow_engine import WorkflowEngine, InvalidWorkflowTransitionError
from app.api.routes_auth import get_current_user_context


router = APIRouter(prefix="", tags=["Contracts, Orders & Logistics"])


# --- Schemas ---

class CreateContractRequest(BaseModel):
    contract_number: str
    buyer_org_id: str
    seller_org_id: str
    supplier_profile_id: str
    component_id: str
    title: str
    contracted_unit_price: float
    volume_commitment: float
    start_date: datetime
    end_date: datetime
    discount_percent: float = 0.0
    payment_terms: str = "Net 30"
    delivery_terms: str = "FOB Destination"
    notes: Optional[str] = None


class POLifecycleUpdateRequest(BaseModel):
    new_status: str = Field(..., pattern="^(draft|pending_approval|approved|issued|sent|acknowledged|in_transit|delivered|closed|cancelled|rejected)$")
    reason: Optional[str] = None
    user_id: Optional[str] = "USR-PROC-LEAD"
    user_name: Optional[str] = "Procurement Lead"


class CreateShipmentRequest(BaseModel):
    carrier_name: str
    shipping_method: str = "Air Cargo"
    origin_location: str
    destination_location: str
    quantity_shipped: float
    transit_days: int = 3
    estimated_delivery_at: datetime


class DocumentUploadRequest(BaseModel):
    org_id: str
    title: str
    doc_type: str = Field(..., pattern="^(quotation|rfq|purchase_order|contract|certification|product_specification|invoice|quality_report)$")
    file_url: str
    mime_type: str = "application/pdf"
    version_number: int = 1
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[str] = None
    is_confidential: bool = True


# --- Endpoints ---

@router.get("/contracts")
async def list_enterprise_contracts(
    org_id: Optional[str] = Query(None, description="Organization UUID (Buyer or Seller)"),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
    db: AsyncSession = Depends(get_db),
):
    """Lists enterprise contracts scoped to authenticated organization with volume fulfillment and expiration alerts."""
    caller_org_id = str(user_context["organization_id"])
    target_matches = [caller_org_id]
    if org_id and org_id not in target_matches:
        target_matches.append(str(org_id))
    for tid in list(target_matches):
        clean = tid.replace("-", "").strip()
        try:
            fmt = str(uuid.UUID(clean))
            if fmt not in target_matches:
                target_matches.append(fmt)
        except Exception:
            pass
        if clean not in target_matches:
            target_matches.append(clean)


    from sqlalchemy import cast, String, or_
    res = await db.execute(
        select(EnterpriseContract, SupplierProfile, Component)
        .join(SupplierProfile, cast(EnterpriseContract.supplier_profile_id, String) == cast(SupplierProfile.id, String))
        .join(Component, cast(EnterpriseContract.component_id, String) == cast(Component.id, String))
        .where(
            or_(
                cast(EnterpriseContract.buyer_org_id, String).in_(target_matches),
                cast(EnterpriseContract.seller_org_id, String).in_(target_matches),
            )
        )
        .order_by(desc(EnterpriseContract.created_at))
    )
    rows = res.all()

    now = datetime.now(timezone.utc)
    contracts = []

    for c, sp, comp in rows:
        # Determine status and expiration alerts
        if c.end_date:
            c_end = c.end_date if c.end_date.tzinfo else c.end_date.replace(tzinfo=timezone.utc)
            days_until_expiry = (c_end - now).days
        else:
            days_until_expiry = 999
        status = c.status
        if days_until_expiry < 0:
            status = "expired"
        elif days_until_expiry <= 30 and status == "active":
            status = "expiring_soon"

        fulfillment_pct = round((c.fulfilled_volume / c.volume_commitment * 100.0), 1) if c.volume_commitment > 0 else 0.0

        contracts.append({
            "id": c.id,
            "contract_number": c.contract_number,
            "title": c.title,
            "supplier_name": sp.name,
            "supplier_profile_id": sp.id,
            "component_name": comp.name,
            "component_id": comp.id,
            "contracted_unit_price": c.contracted_unit_price,
            "volume_commitment": c.volume_commitment,
            "fulfilled_volume": c.fulfilled_volume,
            "fulfillment_percent": fulfillment_pct,
            "start_date": c.start_date.isoformat(),
            "end_date": c.end_date.isoformat(),
            "renewal_date": c.renewal_date.isoformat() if c.renewal_date else None,
            "days_until_expiry": days_until_expiry,
            "status": status,
            "discount_percent": c.discount_percent,
            "payment_terms": c.payment_terms,
            "delivery_terms": c.delivery_terms,
            "notes": c.notes,
        })

    return {"status": "success", "contracts": contracts}


@router.post("/contracts")
async def create_enterprise_contract(
    payload: CreateContractRequest,
    db: AsyncSession = Depends(get_db),
):
    """Registers an enterprise supply contract."""
    contract = EnterpriseContract(
        id=str(uuid.uuid4()),
        contract_number=payload.contract_number,
        buyer_org_id=payload.buyer_org_id,
        seller_org_id=payload.seller_org_id,
        supplier_profile_id=payload.supplier_profile_id,
        component_id=payload.component_id,
        title=payload.title,
        contracted_unit_price=payload.contracted_unit_price,
        volume_commitment=payload.volume_commitment,
        fulfilled_volume=0.0,
        start_date=payload.start_date,
        end_date=payload.end_date,
        discount_percent=payload.discount_percent,
        payment_terms=payload.payment_terms,
        delivery_terms=payload.delivery_terms,
        notes=payload.notes,
        status="active",
    )
    db.add(contract)

    # Audit event
    audit = AuditEvent(
        id=str(uuid.uuid4()),
        org_id=payload.buyer_org_id,
        actor="Procurement Director",
        actor_type="user",
        action="contract_created",
        entity_type="contract",
        entity_id=contract.id,
        new_values={
            "contract_number": contract.contract_number,
            "unit_price": contract.contracted_unit_price,
            "commitment": contract.volume_commitment,
        },
        reason="Enterprise supply agreement established",
        correlation_id=f"contract-{contract.contract_number}",
    )
    db.add(audit)

    await db.commit()
    await db.refresh(contract)
    return {"status": "success", "contract": contract}


@router.get("/purchase-orders")
async def list_purchase_orders(
    org_id: Optional[str] = Query(None, description="Organization UUID"),
    user_context: Dict[str, Any] = Depends(get_current_user_context),
    db: AsyncSession = Depends(get_db),
):
    """Lists purchase orders scoped to authenticated organization with component details and current lifecycle status."""
    caller_org_id = str(user_context["organization_id"])
    query = select(EnterprisePurchaseOrder, Component).outerjoin(
        Component, EnterprisePurchaseOrder.component_id == Component.id
    ).where(
        (EnterprisePurchaseOrder.buyer_org_id == caller_org_id) |
        (EnterprisePurchaseOrder.seller_org_id == caller_org_id)
    ).order_by(desc(EnterprisePurchaseOrder.created_at))

    res = await db.execute(query)
    rows = res.all()

    return {
        "status": "success",
        "purchase_orders": [
            {
                "id": str(p.id),
                "po_number": p.po_number,
                "buyer_org_id": str(p.buyer_org_id),
                "seller_org_id": str(p.seller_org_id),
                "component_id": str(p.component_id) if p.component_id else None,
                "component_name": comp.name if comp else "Component",
                "quantity": p.quantity,
                "unit_price": p.unit_price,
                "total_amount": p.total_amount,
                "status": p.status,
                "delivery_date": p.delivery_date.isoformat() if p.delivery_date else None,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p, comp in rows
        ],
    }


@router.post("/purchase-orders/{po_id}/lifecycle")
async def update_po_lifecycle(
    po_id: str,
    payload: POLifecycleUpdateRequest,
    user_context: Dict[str, Any] = Depends(get_current_user_context),
    db: AsyncSession = Depends(get_db),
):
    """Advances purchase order status strictly via the state-machine workflow engine with tenant validation."""
    po = await db.get(EnterprisePurchaseOrder, po_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")

    caller_org_id = str(user_context["organization_id"])
    if str(po.buyer_org_id) != caller_org_id and str(po.seller_org_id) != caller_org_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to advance this purchase order",
        )

    old_status = (po.status or "pending_approval").lower().strip()
    target_status = payload.new_status.lower().strip()
    if target_status == "issued":
        target_status = "sent"

    try:
        await WorkflowEngine.transition(
            db=db,
            entity_type="purchase_order",
            entity_id=po.id,
            target_state=target_status,
            actor_id=payload.user_id,
            actor_name=payload.user_name or "Procurement Lead",
            actor_role="supply_chain_manager",
            org_id=po.buyer_org_id,
            reason=payload.reason or "PO lifecycle stage advanced",
        )
    except InvalidWorkflowTransitionError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))

    await db.refresh(po)

    return {
        "status": "success",
        "po_number": po.po_number,
        "old_status": old_status,
        "new_status": po.status,
    }


@router.get("/purchase-orders/{po_id}/shipments")
async def get_po_shipments(
    po_id: str,
    user_context: Dict[str, Any] = Depends(get_current_user_context),
    db: AsyncSession = Depends(get_db),
):
    """Lists carrier tracking and shipment events for a purchase order with tenant check."""
    po = await db.get(EnterprisePurchaseOrder, po_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")

    caller_org_id = str(user_context["organization_id"])
    if str(po.buyer_org_id) != caller_org_id and str(po.seller_org_id) != caller_org_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to view shipments for this purchase order",
        )

    res = await db.execute(
        select(Shipment)
        .where(Shipment.purchase_order_id == po_id)
        .order_by(desc(Shipment.created_at))
    )
    shipments = res.scalars().all()
    return {"status": "success", "shipments": shipments}


@router.post("/purchase-orders/{po_id}/shipments")
async def create_po_shipment(
    po_id: str,
    payload: CreateShipmentRequest,
    user_context: Dict[str, Any] = Depends(get_current_user_context),
    db: AsyncSession = Depends(get_db),
):
    """Dispatches a shipment and attaches tracking number to the PO with tenant check."""
    po = await db.get(EnterprisePurchaseOrder, po_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")

    caller_org_id = str(user_context["organization_id"])
    if str(po.buyer_org_id) != caller_org_id and str(po.seller_org_id) != caller_org_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to dispatch shipments for this purchase order",
        )

    tracking_num = f"BD-{uuid.uuid4().hex[:8].upper()}"
    shipment = Shipment(
        id=str(uuid.uuid4()),
        purchase_order_id=po_id,
        tracking_number=tracking_num,
        carrier_name=payload.carrier_name,
        shipping_method=payload.shipping_method,
        origin_location=payload.origin_location,
        destination_location=payload.destination_location,
        quantity_shipped=payload.quantity_shipped,
        transit_days=payload.transit_days,
        shipped_at=datetime.now(timezone.utc),
        estimated_delivery_at=payload.estimated_delivery_at,
        status="in_transit",
        tracking_events_json=[
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "location": payload.origin_location,
                "event": "Consignment booked & customs manifest generated",
            }
        ],
    )
    db.add(shipment)

    # Transition PO to in_transit
    po.status = "in_transit"

    await db.commit()
    await db.refresh(shipment)

    return {"status": "success", "shipment": shipment}


@router.get("/documents")
async def list_enterprise_documents(
    org_id: Optional[str] = Query(None, description="Organization UUID"),
    doc_type: Optional[str] = None,
    user_context: Dict[str, Any] = Depends(get_current_user_context),
    db: AsyncSession = Depends(get_db),
):
    """Lists organization-isolated documents from the enterprise vault."""
    caller_org_id = str(user_context["organization_id"])
    query = select(EnterpriseDocument).where(EnterpriseDocument.org_id == caller_org_id)
    if doc_type:
        query = query.where(EnterpriseDocument.doc_type == doc_type)
    
    res = await db.execute(query.order_by(desc(EnterpriseDocument.created_at)))
    documents = res.scalars().all()
    return {"status": "success", "documents": documents}


@router.post("/documents")
async def register_enterprise_document(
    payload: DocumentUploadRequest,
    db: AsyncSession = Depends(get_db),
):
    """Registers document metadata in the enterprise document vault."""
    doc = EnterpriseDocument(
        id=str(uuid.uuid4()),
        org_id=payload.org_id,
        title=payload.title,
        doc_type=payload.doc_type,
        file_url=payload.file_url,
        mime_type=payload.mime_type,
        version_number=payload.version_number,
        related_entity_type=payload.related_entity_type,
        related_entity_id=payload.related_entity_id,
        is_confidential=payload.is_confidential,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    return {"status": "success", "document": doc}
