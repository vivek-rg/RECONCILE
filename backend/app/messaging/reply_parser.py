"""Supplier Free-Text Reply Parser with Structured Extraction & Confidence Scoring.

Extracts:
- price_per_unit: float
- currency: str (e.g. 'USD')
- lead_time_days: int
- conditions: str
- confidence: float (0.0 - 1.0)
- requires_manual_review: bool (True if confidence < 0.75)
"""

from typing import Dict, Any, Optional
import re
import json
import anthropic
from app.config import settings


def parse_supplier_reply_regex(reply_text: str) -> Dict[str, Any]:
    """Deterministic regex-based reply parser as high-reliability fallback."""
    text_lower = reply_text.lower()

    # 1. Price extraction
    # Matches patterns like $18.50, 18.50/unit, $18, 18.50 USD
    price_match = re.search(r"\$\s*(\d+(?:\.\d{1,2})?)|\b(\d+(?:\.\d{1,2})?)\s*(?:usd|\/unit|\/box|\/roll|dollars)", text_lower)
    price = None
    if price_match:
        price_str = price_match.group(1) or price_match.group(2)
        try:
            price = float(price_str)
        except ValueError:
            price = None

    # 2. Lead time extraction
    # Matches patterns like '5 days', 'in 4 business days', '3-5 days', 'lead time of 6 days'
    lt_match = re.search(r"(\d+)\s*(?:business\s*)?days|\blead\s*time\s*(?:of\s*)?(\d+)", text_lower)
    lead_time = None
    if lt_match:
        lt_str = lt_match.group(1) or lt_match.group(2)
        try:
            lead_time = int(lt_str)
        except ValueError:
            lead_time = None

    # 3. Currency detection
    currency = "USD"
    if "eur" in text_lower or "€" in text_lower:
        currency = "EUR"
    elif "gbp" in text_lower or "£" in text_lower:
        currency = "GBP"

    # 4. Conditions detection
    conditions = []
    if "net 30" in text_lower:
        conditions.append("Net 30 Payment Terms")
    if "fob" in text_lower:
        conditions.append("FOB Shipping Point")
    if "subject to" in text_lower:
        conditions.append("Subject to prior raw material inventory")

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
        "conditions": "; ".join(conditions) if conditions else "Standard delivery",
        "confidence": confidence,
        "requires_manual_review": requires_manual_review,
        "extraction_method": "deterministic_regex_fallback"
    }


async def parse_supplier_reply(reply_text: str) -> Dict[str, Any]:
    """Parse unstructured vendor reply using Claude structured JSON output mode with regex fallback."""
    if not settings.ANTHROPIC_API_KEY or settings.ANTHROPIC_API_KEY.startswith("your_"):
        return parse_supplier_reply_regex(reply_text)

    prompt = (
        f"You are a structured data extractor parsing an MSME supplier's quotation email or WhatsApp reply.\n"
        f"Extract the following exact JSON fields from the reply text below:\n"
        f"- price_per_unit: float (or null if not mentioned)\n"
        f"- currency: string (e.g. 'USD')\n"
        f"- lead_time_days: integer (or null if not mentioned)\n"
        f"- conditions: string summarizing payment, delivery, or MOQ constraints\n"
        f"- confidence: float between 0.0 and 1.0 assessing clarity of extraction\n\n"
        f"Supplier Reply:\n\"\"\"{reply_text}\"\"\"\n\n"
        f"OUTPUT ONLY VALID JSON with the exact keys: price_per_unit, currency, lead_time_days, conditions, confidence."
    )

    try:
        client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        response = await client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=250,
            messages=[{"role": "user", "content": prompt}]
        )
        raw_text = response.content[0].text.strip()
        # Clean markdown fences if any
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        if raw_text.startswith("```"):
            raw_text = raw_text[3:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]

        parsed = json.loads(raw_text.strip())
        price = parsed.get("price_per_unit")
        lt = parsed.get("lead_time_days")
        conf = float(parsed.get("confidence", 0.85))

        return {
            "price_per_unit": float(price) if price is not None else None,
            "currency": str(parsed.get("currency", "USD")),
            "lead_time_days": int(lt) if lt is not None else None,
            "conditions": str(parsed.get("conditions", "Standard")),
            "confidence": round(min(1.0, max(0.0, conf)), 2),
            "requires_manual_review": bool(conf < settings.REPLY_CONFIDENCE_THRESHOLD),
            "extraction_method": "claude_structured_json"
        }
    except Exception as e:
        print(f"Claude structured parsing failed: {e}. Falling back to regex.")

    return parse_supplier_reply_regex(reply_text)
