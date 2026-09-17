"""SMTP Email Fallback client for RFQ dispatch."""

from typing import Dict, Any, Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone

from app.config import settings
from app.db.session import SessionLocal
from app.models.audit_log import RFQMessage


def send_email_rfq(
    recommendation_id: str,
    supplier_id: str,
    to_email: str,
    subject: str,
    message_text: str,
    data_provenance: str = "real",
) -> Dict[str, Any]:
    """Dispatch an RFQ message via SMTP email or mock delivery."""
    sent_at = datetime.now(timezone.utc)
    delivery_status = "sent"

    if (
        settings.SMTP_HOST
        and settings.SMTP_USER
        and not settings.SMTP_HOST.startswith("smtp.example")
    ):
        try:
            msg = MIMEMultipart()
            msg["From"] = settings.SMTP_FROM_EMAIL
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.attach(MIMEText(message_text, "plain"))

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                if settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
        except Exception as e:
            print(f"SMTP Email dispatch failed: {e}. Falling back to recorded sandbox message.")
            delivery_status = "simulated_email_recorded"
    else:
        delivery_status = "simulated_email_recorded"

    # Persist RFQMessage row in database
    db = SessionLocal()
    try:
        rfq_row = RFQMessage(
            recommendation_id=recommendation_id,
            supplier_id=supplier_id,
            channel="email",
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
        "channel": "email",
        "recipient": to_email,
        "delivery_status": delivery_status,
        "data_provenance": data_provenance,
        "sent_at": sent_at.isoformat()
    }
