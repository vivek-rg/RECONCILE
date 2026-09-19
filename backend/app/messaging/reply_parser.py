"""Supplier Free-Text Reply Parser with Structured Extraction & Confidence Scoring.

Extracts:
- price_per_unit: float
- currency: str (e.g. 'INR', 'USD')
- lead_time_days: int
- conditions: str
- confidence: float (0.0 - 1.0)
- requires_manual_review: bool (True if confidence < 0.75)
"""

from typing import Dict, Any, Optional
import re
import json
import logging
from app.config import settings
from app.services.groq_provider import groq_provider

logger = logging.getLogger("reconcile.reply_parser")


def parse_supplier_reply_regex(reply_text: str) -> Dict[str, Any]:
    """Deterministic regex-based reply parser as high-reliability fallback."""
    text_lower = reply_text.lower()

    # 1. Price extraction (supports ₹, $, USD, INR, /unit, etc.)
    price_match = re.search(
        r"(?:[\$₹]|rs\.?|inr|usd)\s*(\d+(?:\.\d{1,2})?)|\b(\d+(?:\.\d{1,2})?)\s*(?:usd|inr|\/unit|rupees|dollars)",
        text_lower,
    )
    price = None
    if price_match:
        price_str = price_match.group(1) or price_match.group(2)
        try:
            price = float(price_str)
        except ValueError:
            price = None

    # 2. Lead time extraction
    lt_match = re.search(r"(\d+)\s*(?:business\s*)?days|\blead\s*time\s*(?:of\s*)?(\d+)", text_lower)
    lead_time = None
    if lt_match:
        lt_str = lt_match.group(1) or lt_match.group(2)
        try:
            lead_time = int(lt_str)
        except ValueError:
            lead_time = None

    # 3. Currency detection
    currency = "INR"
    if "$" in text_lower or "usd" in text_lower:
        currency = "USD"
    elif "eur" in text_lower or "€" in text_lower:
        currency = "EUR"

    # 4. Conditions detection
    conditions = []
    if "net 30" in text_lower or "30 days" in text_lower:
        conditions.append("Net 30 Payment Terms")
    if "moq" in text_lower:
        conditions.append("MOQ conditions apply")
    if "subject to" in text_lower:
        conditions.append("Subject to component availability")

    # 5. Confidence scoring
    confidence = 0.50
    if price is not None and price > 0:
        confidence += 0.30
    if lead_time is not None and lead_time > 0:
        confidence += 0.15
    if len(conditions) > 0:
        confidence += 0.05

    confidence = round(min(1.0, confidence), 2)
    requires_manual_review = bool(confidence < settings.REPLY_CONFIDENCE_THRESHOLD)

    return {
        "price_per_unit": price,
        "currency": currency,
        "lead_time_days": lead_time,
        "conditions": "; ".join(conditions) if conditions else "Standard terms",
        "confidence": confidence,
        "requires_manual_review": requires_manual_review,
        "extraction_method": "deterministic_regex_fallback",
    }


async def parse_supplier_reply(reply_text: str) -> Dict[str, Any]:
    """Parse unstructured vendor reply using Groq JSON completion with regex fallback."""
    prompt = (
        f"You are a structured data extractor parsing a B2B supplier's quotation response.\n"
        f"Extract the following exact JSON fields from the reply text below:\n"
        f"- price_per_unit: float (or null if not mentioned)\n"
        f"- currency: string (e.g. 'INR' or 'USD')\n"
        f"- lead_time_days: integer (or null if not mentioned)\n"
        f"- conditions: string summarizing payment, delivery, or MOQ constraints\n"
        f"- confidence: float between 0.0 and 1.0 assessing clarity of extraction\n\n"
        f"Supplier Reply:\n\"\"\"{reply_text}\"\"\"\n\n"
        f"OUTPUT ONLY VALID JSON with the exact keys: price_per_unit, currency, lead_time_days, conditions, confidence."
    )

    try:
        res = await groq_provider.json_completion(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
        )
        parsed = res.get("data", {})
        if parsed and ("price_per_unit" in parsed or "lead_time_days" in parsed):
            price = parsed.get("price_per_unit")
            lt = parsed.get("lead_time_days")
            conf = float(parsed.get("confidence", 0.90))

            return {
                "price_per_unit": float(price) if price is not None else None,
                "currency": str(parsed.get("currency", "INR")),
                "lead_time_days": int(lt) if lt is not None else None,
                "conditions": str(parsed.get("conditions", "Standard")),
                "confidence": round(min(1.0, max(0.0, conf)), 2),
                "requires_manual_review": bool(conf < settings.REPLY_CONFIDENCE_THRESHOLD),
                "extraction_method": "groq_structured_json",
            }
    except Exception as e:
        logger.warning("Groq structured reply parser exception: %s. Using regex fallback.", e)

    return parse_supplier_reply_regex(reply_text)
