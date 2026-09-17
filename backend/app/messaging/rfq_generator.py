"""RFQ Generator for drafting concise, professional procurement requests (<60 words).

RULE: Receives ONLY Sourcing Agent calculated data (supplier name, item, quantity, date).
Never invents or estimates numeric prices or lead times.
"""

from typing import Dict, Any, Optional
import json
import anthropic
from app.config import settings


def generate_rfq_fallback(supplier_name: str, item_name: str, quantity: float, required_lead_time_days: int) -> str:
    """Deterministic fallback RFQ generator strictly under 60 words."""
    return (
        f"Hi {supplier_name} team, Reconcile Procurement is requesting an urgent quote for "
        f"{quantity:,.0f} units of {item_name}. Required delivery is within {required_lead_time_days} days. "
        f"Please reply with your best unit price ($USD) and confirmed lead time. Thank you!"
    )


async def generate_rfq_message(
    supplier_name: str,
    item_name: str,
    quantity: float,
    required_lead_time_days: int,
) -> str:
    """Generate concise professional RFQ message via Claude API with deterministic fallback."""
    if not settings.ANTHROPIC_API_KEY or settings.ANTHROPIC_API_KEY.startswith("your_"):
        return generate_rfq_fallback(supplier_name, item_name, quantity, required_lead_time_days)

    prompt = (
        f"You are a professional procurement officer for an MSME manufacturer. "
        f"Draft a concise, professional RFQ message to supplier '{supplier_name}' requesting an urgent quote for "
        f"{quantity:,.0f} units of '{item_name}' with delivery needed within {required_lead_time_days} days. "
        f"Ask them to confirm unit price and lead time. "
        f"CRITICAL CONSTRAINT: Keep the entire message strictly under 60 words. Do not invent any pricing."
    )

    try:
        client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        response = await client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=150,
            messages=[{"role": "user", "content": prompt}]
        )
        content = response.content[0].text.strip()
        # Verify length
        if len(content.split()) <= 70:
            return content
    except Exception as e:
        print(f"Claude API RFQ generation failed: {e}. Using deterministic template fallback.")

    return generate_rfq_fallback(supplier_name, item_name, quantity, required_lead_time_days)
