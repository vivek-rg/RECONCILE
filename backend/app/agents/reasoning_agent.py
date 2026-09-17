"""Reasoning Agent (Agent 3/4) — Phase 4 Stub.

In Phase 4, this agent provides deterministic passthrough string formatting.
Full Claude LLM RFQ drafting, WhatsApp/Email dispatches, and free-text reply parsing are wired in Phase 5.
"""

from typing import Dict, Any, List


class ReasoningAgentStub:
    """Phase 4 Stub for the Reasoning Agent."""

    def __init__(self):
        self.agent_name = "REASONING_AGENT"

    def synthesize_explanation(
        self,
        monitoring_data: Dict[str, Any],
        sourcing_data: Dict[str, Any]
    ) -> str:
        """Generate deterministic explanation text referencing Sourcing Agent calculations."""
        if sourcing_data.get("is_no_action"):
            return (
                f"No reallocation recommended: Alternative backup options either incur switching "
                f"costs exceeding expected savings or exceed lead-time thresholds."
            )

        allocs = sourcing_data.get("allocations", [])
        if not allocs:
            return "No feasible backup allocation found under active constraints."

        primary_alloc = allocs[0]
        supp_name = primary_alloc["supplier_name"]
        unit_p = primary_alloc["unit_price"]
        savings = sourcing_data.get("expected_savings", 0.0)

        return (
            f"Reallocated volume to {supp_name} at ${unit_p:.2f}/unit with lead time of "
            f"{primary_alloc['lead_time_days']} days, yielding projected net savings of ${savings:,.2f}."
        )


reasoning_agent = ReasoningAgentStub()
