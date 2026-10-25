"""FastAPI routes for RFQ Drafting, Multi-Channel Dispatch, Reply Parsing, and Contract Compliance."""

from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import SessionLocal
from app.messaging.rfq_generator import generate_rfq_message, generate_rfq_fallback
from app.messaging.whatsapp_client import send_whatsapp_rfq
from app.messaging.email_client import send_email_rfq
from app.messaging.reply_parser import parse_supplier_reply
from app.policy_lookup.contract_lookup import check_contract_compliance

router = APIRouter()


class RFQDraftRequest(BaseModel):
    supplier_name: str
    item_name: str
    quantity: float
    required_lead_time_days: int = 7


class RFQSendRequest(BaseModel):
    recommendation_id: str
    supplier_id: str
    channel: str = "whatsapp"  # 'whatsapp' | 'email'
    recipient: str  # Phone number or email address
    message_text: str
    data_provenance: str = "real"


class ReplyParseRequest(BaseModel):
    reply_text: str


class ContractComplianceRequest(BaseModel):
    supplier_id: str
    allocated_quantity: float


@router.post("/messaging/rfq/draft")
async def draft_rfq_endpoint(payload: RFQDraftRequest):
    """Draft a concise, professional RFQ message (<60 words)."""
    message = await generate_rfq_message(
        supplier_name=payload.supplier_name,
        item_name=payload.item_name,
        quantity=payload.quantity,
        required_lead_time_days=payload.required_lead_time_days
    )
    return {"supplier_name": payload.supplier_name, "message_text": message, "word_count": len(message.split())}


@router.post("/messaging/rfq/send")
async def send_rfq_endpoint(payload: RFQSendRequest):
    """Dispatch an RFQ message via Twilio WhatsApp Sandbox or SMTP Email fallback."""
    if payload.channel == "email":
        res = send_email_rfq(
            recommendation_id=payload.recommendation_id,
            supplier_id=payload.supplier_id,
            to_email=payload.recipient,
            subject="Urgent Request for Quotation - Reconcile Procurement",
            message_text=payload.message_text,
            data_provenance=payload.data_provenance
        )
    else:
        res = send_whatsapp_rfq(
            recommendation_id=payload.recommendation_id,
            supplier_id=payload.supplier_id,
            to_phone=payload.recipient,
            message_text=payload.message_text,
            data_provenance=payload.data_provenance
        )
    return res


@router.post("/messaging/reply/parse")
async def parse_reply_endpoint(payload: ReplyParseRequest):
    """Extract structured quotation parameters from free-text vendor reply."""
    parsed = await parse_supplier_reply(payload.reply_text)
    return parsed


@router.post("/contracts/compliance-check")
async def contract_check_endpoint(payload: ContractComplianceRequest):
    """Perform keyword/field contract compliance check against master agreement terms."""
    sync_db = SessionLocal()
    try:
        compliance = check_contract_compliance(
            supplier_id=payload.supplier_id,
            allocated_quantity=payload.allocated_quantity,
            db=sync_db
        )
        return compliance
    finally:
        sync_db.close()
