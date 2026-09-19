"""RFQ Generator for drafting concise, professional procurement requests (<60 words).

RULE: Receives ONLY calculated business data (supplier name, item, quantity, date).
Never invents or estimates numeric prices or lead times.
"""

from typing import Dict, Any, Optional
import json
import logging
from app.config import settings
from app.services.groq_provider import groq_provider

logger = logging.getLogger("reconcile.rfq_generator")


def generate_rfq_fallback(supplier_name: str, item_name: str, quantity: float, required_lead_time_days: int) -> str:
    """Deterministic fallback RFQ generator strictly under 60 words."""
    return (
        f"Dear {supplier_name} team, Reconcile Procurement requests a formal quote for "
        f"{quantity:,.0f} units of {item_name} with required delivery within {required_lead_time_days} days. "
        f"Please provide your confirmed unit price (INR/USD), MOQ, and delivery schedule. Thank you."
    )


async def generate_rfq_message(
    supplier_name: str,
    item_name: str,
    quantity: float,
    required_lead_time_days: int,
) -> str:
    """Generate concise professional RFQ message via Groq API with deterministic fallback."""
    prompt = (
        f"You are a professional procurement manager for a tier-1 mobile hardware manufacturer. "
        f"Draft a concise, professional RFQ message to supplier '{supplier_name}' requesting a firm quote for "
        f"{quantity:,.0f} units of '{item_name}' with delivery required within {required_lead_time_days} days. "
        f"Request unit pricing, MOQ, and lead time confirmation. "
        f"CRITICAL RULE: Keep the entire message strictly under 55 words. Never invent pricing numbers."
    )

    try:
        res = await groq_provider.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150,
            temperature=0.2,
        )
        content = res.get("content", "").strip()
        if content and len(content.split()) <= 70:
            return content
    except Exception as e:
        logger.warning("Groq RFQ generation encountered issue: %s. Using deterministic fallback.", e)

    return generate_rfq_fallback(supplier_name, item_name, quantity, required_lead_time_days)
