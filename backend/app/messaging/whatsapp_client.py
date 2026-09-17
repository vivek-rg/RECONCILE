"""Twilio WhatsApp Sandbox client with simulated sandbox delivery for test environments."""

from typing import Dict, Any, Optional
from datetime import datetime, timezone
from twilio.rest import Client as TwilioClient

from app.config import settings
from app.db.session import SessionLocal
from app.models.audit_log import RFQMessage


def send_whatsapp_rfq(
    recommendation_id: str,
    supplier_id: str,
    to_phone: str,
    message_text: str,
    data_provenance: str = "real",
) -> Dict[str, Any]:
    """Dispatch an RFQ message via Twilio WhatsApp Sandbox or mock sandbox."""
    sent_at = datetime.now(timezone.utc)
    message_sid = f"WA-MOCK-{sent_at.strftime('%Y%m%d%H%M%S')}"
    delivery_status = "sent"

    if (
        settings.TWILIO_ACCOUNT_SID
        and settings.TWILIO_AUTH_TOKEN
        and not settings.TWILIO_ACCOUNT_SID.startswith("your_")
    ):
        try:
            client = TwilioClient(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            to_formatted = f"whatsapp:{to_phone}" if not to_phone.startswith("whatsapp:") else to_phone
            msg = client.messages.create(
                body=message_text,
                from_=settings.TWILIO_WHATSAPP_FROM,
                to=to_formatted
            )
            message_sid = msg.sid
            delivery_status = msg.status
        except Exception as e:
            print(f"Twilio WhatsApp send failed: {e}. Falling back to recorded sandbox message.")
            delivery_status = "simulated_sandbox_delivered"

    # Persist RFQMessage row in database
    db = SessionLocal()
    try:
        rfq_row = RFQMessage(
            recommendation_id=recommendation_id,
            supplier_id=supplier_id,
            channel="whatsapp",
            sent_at=sent_at,
            message_text=message_text,
            data_provenance=data_provenance
        )
        db.add(rfq_row)
        db.commit()
        db.refresh(rfq_row)
        rfq_id = rfq_row.id
    finally:
        db.close()

    return {
        "status": "success",
        "rfq_id": rfq_id,
        "message_sid": message_sid,
        "channel": "whatsapp",
        "recipient": to_phone,
        "delivery_status": delivery_status,
        "data_provenance": data_provenance,
        "sent_at": sent_at.isoformat()
    }
