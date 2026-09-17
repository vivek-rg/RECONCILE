"""Reasoning Agent (Agent 3/4) — LLM Communication & Grounded Justifications.

Responsibilities:
1. RFQ Message Drafting (<60 words) via messaging/rfq_generator.py.
2. Unstructured Vendor Reply Parsing with Confidence Gating via messaging/reply_parser.py.
3. Grounded Narrative Explanation (<40 words) referencing only computed figures.

STRICT RULE: The LLM NEVER invents or estimates numeric scores, prices, lead times, or risk values.
All metrics are supplied directly from the Sourcing Agent.
"""

from typing import Dict, Any, Optional
import json
import anthropic
from app.config import settings
from app.messaging.rfq_generator import generate_rfq_message, generate_rfq_fallback
from app.messaging.reply_parser import parse_supplier_reply, parse_supplier_reply_regex


class ReasoningAgent:
    """Agent responsible for natural language communication, RFQ drafting, and grounded justifications."""

    def __init__(self):
        self.agent_name = "REASONING_AGENT"

    def synthesize_explanation_fallback(
        self,
        monitoring_data: Dict[str, Any],
        sourcing_data: Dict[str, Any]
    ) -> str:
        """Deterministic, grounded explanation fallback under 40 words."""
        if sourcing_data.get("is_no_action"):
            return "No supplier switch recommended: Alternative switching costs exceed projected savings."

        allocs = sourcing_data.get("allocations", [])
        if not allocs:
            return "No feasible backup allocation found under active capacity and contract constraints."

        primary = allocs[0]
        savings = sourcing_data.get("expected_savings", 0.0)
        return (
            f"Reallocating to {primary['supplier_name']} at ${primary['unit_price']:.2f}/unit "
            f"({primary['lead_time_days']}d lead time) secures supply and saves ${savings:,.2f}."
        )

    async def synthesize_explanation(
        self,
        monitoring_data: Dict[str, Any],
        sourcing_data: Dict[str, Any]
    ) -> str:
        """Generate a grounded, concise (<40 words) explanation citing only computed figures."""
        if not settings.ANTHROPIC_API_KEY or settings.ANTHROPIC_API_KEY.startswith("your_"):
            return self.synthesize_explanation_fallback(monitoring_data, sourcing_data)

        allocs = sourcing_data.get("allocations", [])
        if not allocs:
            return self.synthesize_explanation_fallback(monitoring_data, sourcing_data)

        primary = allocs[0]
        savings = sourcing_data.get("expected_savings", 0.0)
        var = monitoring_data.get("value_at_risk_usd", 0.0)

        prompt = (
            f"You are the procurement reasoning assistant for Reconcile. Write a concise, factual "
            f"explanation under 35 words justifying the sourcing recommendation.\n"
            f"FACTS (Do not change or invent numbers):\n"
            f"- Disruption Value-at-Risk: ${var:,.2f}\n"
            f"- Recommended Backup Supplier: {primary['supplier_name']}\n"
            f"- Unit Price: ${primary['unit_price']:.2f}\n"
            f"- Lead Time: {primary['lead_time_days']} days\n"
            f"- Expected Net Savings: ${savings:,.2f}\n\n"
            f"Write ONLY the justification in 1-2 sentences. Keep it strictly under 35 words."
        )

        try:
            client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
            response = await client.messages.create(
                model=settings.ANTHROPIC_MODEL,
                max_tokens=100,
                messages=[{"role": "user", "content": prompt}]
            )
            text = response.content[0].text.strip()
            if len(text.split()) <= 45:
                return text
        except Exception as e:
            print(f"Claude explanation generation failed: {e}. Using deterministic fallback.")

        return self.synthesize_explanation_fallback(monitoring_data, sourcing_data)

    async def draft_rfq(
        self,
        supplier_name: str,
        item_name: str,
        quantity: float,
        required_lead_time_days: int
    ) -> str:
        """Draft a concise RFQ message (<60 words)."""
        return await generate_rfq_message(
            supplier_name=supplier_name,
            item_name=item_name,
            quantity=quantity,
            required_lead_time_days=required_lead_time_days
        )

    async def parse_reply(self, reply_text: str) -> Dict[str, Any]:
        """Parse unstructured vendor reply into structured JSON."""
        return await parse_supplier_reply(reply_text)


reasoning_agent = ReasoningAgent()
