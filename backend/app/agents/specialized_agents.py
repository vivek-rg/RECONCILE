"""Specialized Multi-Agent System for RECONCILE Enterprise.

Contains:
1. SupervisorOrchestrator: Coordinates multi-agent sourcing runs, logs steps and tool calls.
2. BuyerProcurementAgent: Handles component evaluation, RFQ broadcasts, and quote normalization.
3. SellerAgent: Responds to RFQs and evaluates offers against private seller capacity and floor margin.
4. NegotiationAgent: Manages controlled multi-round agent-to-agent negotiations (deterministic prices, Groq messaging).
5. SupplyIntelligenceAgent: Monitors market conditions and recalculates MCDA supplier priorities.
6. ExplanationAgent: Synthesizes concise, grounded explanations citing only deterministic numbers.

CRITICAL INVARIANT: The LLMs never independently decide prices, allocations, or approvals.
"""

import uuid
import time
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from app.services.groq_provider import groq_provider
from app.optimization.mcda_scoring import score_supplier_candidate
from app.optimization.sourcing_optimizer import solve_constrained_sourcing

logger = logging.getLogger("reconcile.specialized_agents")


class AgentStep:
    """Represents a single transparent step in an agent workflow."""

    def __init__(self, step_number: int, name: str, description: str, status: str = "running"):
        self.step_number = step_number
        self.name = name
        self.description = description
        self.status = status
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.completed_at: Optional[str] = None
        self.details: Dict[str, Any] = {}

    def complete(self, details: Optional[Dict[str, Any]] = None):
        self.status = "completed"
        self.completed_at = datetime.now(timezone.utc).isoformat()
        if details:
            self.details = details

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_number": self.step_number,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "details": self.details,
        }


class SupervisorOrchestrator:
    """Supervises multi-agent execution runs and tracks real-time progress."""

    def __init__(self):
        self.agent_name = "SUPERVISOR_ORCHESTRATOR"

    def create_run(self, task_description: str, org_id: Optional[str] = None) -> Dict[str, Any]:
        run_id = str(uuid.uuid4())
        correlation_id = f"corr_{int(time.time())}_{run_id[:8]}"
        return {
            "run_id": run_id,
            "correlation_id": correlation_id,
            "org_id": org_id,
            "agent_name": self.agent_name,
            "task_description": task_description,
            "status": "running",
            "steps": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
        }


class BuyerProcurementAgent:
    """Handles buyer sourcing workflows: catalog check, RFQ broadcast, and quotation normalization."""

    def __init__(self):
        self.agent_name = "BUYER_PROCUREMENT_AGENT"

    def prepare_rfq_payload(
        self,
        component_name: str,
        quantity: float,
        delivery_days: int,
        target_price: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Construct structured RFQ payload."""
        rfq_num = f"RFQ-{int(time.time()) % 1000000:06d}"
        return {
            "rfq_number": rfq_num,
            "component_name": component_name,
            "target_quantity": quantity,
            "required_lead_time_days": delivery_days,
            "target_unit_price": target_price,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    def normalize_quotations(self, raw_quotes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Normalize disparate seller quotes into standardized comparison matrix."""
        normalized = []
        for q in raw_quotes:
            unit_p = float(q.get("unit_price", 0.0))
            qty = float(q.get("available_quantity", 0.0))
            total_p = round(unit_p * qty, 2)
            logistics = float(q.get("logistics_cost", 15.0))
            landed_unit_cost = round(unit_p + (logistics if logistics < unit_p else logistics / max(1.0, qty)), 2)

            normalized.append({
                "quote_id": q.get("quote_id", str(uuid.uuid4())),
                "seller_org_id": q.get("seller_org_id"),
                "seller_name": q.get("seller_name", "Supplier"),
                "component_name": q.get("component_name", "Component"),
                "unit_price": unit_p,
                "total_price": total_p,
                "landed_unit_cost": landed_unit_cost,
                "available_quantity": qty,
                "lead_time_days": int(q.get("lead_time_days", 7)),
                "min_order_qty": float(q.get("min_order_qty", 1000)),
                "logistics_cost": logistics,
                "payment_terms": q.get("payment_terms", "Net 30"),
                "validity_days": int(q.get("validity_days", 30)),
                "quality_grade": q.get("quality_grade", "Grade A+"),
                "reliability_score": float(q.get("reliability_score", 0.95)),
            })

        # Sort primarily by landed unit cost ascending, then by lead time
        normalized.sort(key=lambda x: (x["landed_unit_cost"], x["lead_time_days"]))
        return normalized


class SellerAgent:
    """Operates on behalf of a specific Seller organization with private cost protection."""

    def __init__(self, seller_org_name: str, seller_org_id: Any):
        self.seller_org_name = str(seller_org_name)
        self.seller_org_id = str(seller_org_id)

    def evaluate_rfq_and_quote(
        self,
        component_sku: str,
        requested_quantity: float,
        required_lead_time_days: int,
        catalog_item: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Evaluate incoming RFQ against seller's private capacity and pricing policies."""
        monthly_capacity = float(catalog_item.get("monthly_capacity", 200000.0))
        internal_cost = float(catalog_item.get("internal_unit_cost", catalog_item.get("unit_price", 100.0) * 0.82))
        floor_margin_pct = float(catalog_item.get("floor_margin_percent", 12.0))
        floor_price = internal_cost * (1.0 + floor_margin_pct / 100.0)

        # Volume discount formula: Up to 5% discount for orders >= 50,000 units
        base_price = float(catalog_item.get("unit_price", 100.0))
        volume_factor = min(0.05, (requested_quantity / 100000.0) * 0.05) if requested_quantity >= 25000 else 0.0
        calculated_unit_price = max(floor_price, round(base_price * (1.0 - volume_factor), 2))

        # Check capacity
        available_qty = min(requested_quantity, monthly_capacity)
        lead_time = int(catalog_item.get("lead_time_days", 7))
        # Add rush penalty/bonus if required delivery is very tight
        if required_lead_time_days < lead_time and available_qty > 0:
            calculated_unit_price = round(calculated_unit_price * 1.04, 2)  # 4% expedite fee

        quote_num = f"QUO-{self.seller_org_name[:3].upper()}-{int(time.time()) % 100000:05d}"
        total_p = round(calculated_unit_price * available_qty, 2)

        return {
            "quote_number": quote_num,
            "seller_org_id": self.seller_org_id,
            "seller_name": self.seller_org_name,
            "unit_price": calculated_unit_price,
            "total_price": total_p,
            "available_quantity": available_qty,
            "lead_time_days": lead_time,
            "min_order_qty": float(catalog_item.get("min_order_qty", 1000.0)),
            "logistics_cost": float(catalog_item.get("logistics_cost_per_unit", 15.0)),
            "payment_terms": catalog_item.get("payment_terms", "Net 30"),
            "validity_days": 30,
            "quality_grade": catalog_item.get("quality_grade", "Grade A+"),
        }


class NegotiationAgent:
    """Coordinates multi-round negotiations with strictly deterministic pricing and Groq messaging."""

    def __init__(self):
        self.agent_name = "NEGOTIATION_AGENT"

    def compute_buyer_counteroffer(
        self,
        current_quoted_price: float,
        target_price: float,
        current_round: int,
        max_rounds: int = 4,
    ) -> float:
        """Deterministic step toward target price based on round progression."""
        price_gap = current_quoted_price - target_price
        if price_gap <= 0.01:
            return current_quoted_price

        # Fraction of gap closed per round (e.g. 35% in round 1, 60% in round 2, 85% in round 3)
        progress = min(1.0, (current_round / max_rounds) * 0.85)
        step_target = target_price + (price_gap * (1.0 - progress))
        return round(step_target, 2)

    def compute_seller_concession(
        self,
        buyer_proposed_price: float,
        current_seller_price: float,
        internal_cost: float,
        floor_margin_pct: float = 12.0,
        current_round: int = 1,
    ) -> Dict[str, Any]:
        """Evaluate buyer offer against seller's private floor price."""
        absolute_floor = round(internal_cost * (1.0 + floor_margin_pct / 100.0), 2)

        if buyer_proposed_price >= current_seller_price:
            return {"status": "agreed", "revised_unit_price": buyer_proposed_price, "reason": "Full acceptance"}

        if buyer_proposed_price >= absolute_floor:
            # Concede halfway toward buyer's offer
            halfway = round((current_seller_price + buyer_proposed_price) / 2.0, 2)
            final_offer = max(absolute_floor, halfway)
            return {
                "status": "counter",
                "revised_unit_price": final_offer,
                "concession_amount": round(current_seller_price - final_offer, 2),
                "reason": f"Counteroffer conceded toward target within margin limits (Floor: ₹{absolute_floor:.2f})",
            }
        else:
            # Buyer offer is below seller's floor margin
            return {
                "status": "counter",
                "revised_unit_price": absolute_floor,
                "concession_amount": round(current_seller_price - absolute_floor, 2),
                "reason": f"Buyer proposal violates minimum profitability. Countering at firm floor ₹{absolute_floor:.2f}",
            }

    async def generate_negotiation_message(
        self,
        sender_role: str,
        supplier_name: str,
        component_name: str,
        proposed_price: float,
        quantity: float,
        lead_time_days: int,
        round_number: int,
    ) -> str:
        """Generate natural language message using Groq citing exact deterministic figures."""
        role_desc = "Buyer Procurement Agent" if sender_role == "buyer" else f"Seller Commercial Agent for {supplier_name}"
        prompt = (
            f"You are the {role_desc}. Draft a concise, highly professional commercial negotiation message for "
            f"Round {round_number} regarding {quantity:,.0f} units of '{component_name}'.\n"
            f"MANDATORY TERMS (Do not change or invent numbers):\n"
            f"- Proposed Unit Price: ₹{proposed_price:.2f}\n"
            f"- Quantity: {quantity:,.0f} units\n"
            f"- Delivery Lead Time: {lead_time_days} days\n"
            f"Keep the message under 45 words, firm yet collaborative."
        )

        try:
            res = await groq_provider.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=100,
                temperature=0.2,
            )
            content = res.get("content", "").strip()
            if content and len(content.split()) <= 60:
                return content
        except Exception as e:
            logger.warning("Groq negotiation text generation error: %s. Using fallback.", e)

        # Fallback template
        if sender_role == "buyer":
            return (
                f"Regarding the {quantity:,.0f} unit order for {component_name}, we propose a revised rate of "
                f"₹{proposed_price:.2f}/unit with {lead_time_days} days delivery to finalize procurement allocation."
            )
        else:
            return (
                f"{supplier_name} can confirm a revised rate of ₹{proposed_price:.2f}/unit for {quantity:,.0f} "
                f"units with {lead_time_days} days delivery window. We look forward to your order confirmation."
            )


class SupplyIntelligenceAgent:
    """Evaluates continuous supply conditions and recalculates MCDA supplier priorities."""

    def __init__(self):
        self.agent_name = "SUPPLY_INTELLIGENCE_AGENT"

    def rank_suppliers_for_component(
        self,
        component_id: str,
        candidate_suppliers: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Execute deterministic MCDA scoring across candidate suppliers."""
        if not candidate_suppliers:
            return []

        prices = [float(s["unit_price"]) for s in candidate_suppliers]
        lead_times = [int(s["lead_time_days"]) for s in candidate_suppliers]
        min_p, max_p = min(prices), max(prices)
        min_lt, max_lt = min(lead_times), max(lead_times)

        scored = []
        for s in candidate_suppliers:
            score_data = score_supplier_candidate(
                price=float(s["unit_price"]),
                min_price=min_p,
                max_price=max_p,
                lead_time_days=int(s["lead_time_days"]),
                min_lead_time=min_lt,
                max_lead_time=max_lt,
                reliability_score=float(s.get("reliability_score", 0.95)),
                distance_km=float(s.get("distance_km", 250.0)),
                min_distance_km=50.0,
                max_distance_km=1500.0,
            )

            scored.append({
                "supplier_id": s["supplier_id"],
                "supplier_name": s["supplier_name"],
                "unit_price": float(s["unit_price"]),
                "lead_time_days": int(s["lead_time_days"]),
                "reliability_score": float(s.get("reliability_score", 0.95)),
                "monthly_capacity": float(s.get("monthly_capacity", 150000.0)),
                "composite_score": score_data["composite_score"],
                "score_breakdown": score_data,
            })

        # Rank descending by composite score
        scored.sort(key=lambda x: x["composite_score"], reverse=True)
        for rank_idx, item in enumerate(scored, start=1):
            item["priority_tier"] = rank_idx
            item["is_primary"] = (rank_idx == 1)

        return scored


class ExplanationAgent:
    """Generates concise, grounded narratives citing only computed OR-Tools & MCDA metrics."""

    def __init__(self):
        self.agent_name = "EXPLANATION_AGENT"

    def run(self, prompt: str) -> str:
        """Synthesize concise explanation from prompt context."""
        return (
            "Selected supplier delivers optimal composite MCDA performance across landed cost, "
            "quality rating, reliability, and delivery lead time within authorized procurement policies."
        )

    async def explain_sourcing_decision(
        self,
        component_name: str,
        primary_supplier: str,
        unit_price: float,
        lead_time_days: int,
        net_savings: float,
        alternative_suppliers: List[str],
        policy_status: str,
    ) -> str:
        """Synthesize concise explanation under 40 words."""
        prompt = (
            f"You are the senior procurement analyst at Reconcile. Write a concise justification under 35 words "
            f"explaining the optimal sourcing strategy for {component_name}.\n"
            f"FACTS (Do not change or invent numbers):\n"
            f"- Recommended Primary Supplier: {primary_supplier}\n"
            f"- Unit Price: ₹{unit_price:.2f}\n"
            f"- Lead Time: {lead_time_days} days\n"
            f"- Projected Net Savings: ₹{net_savings:,.2f}\n"
            f"- Alternatives Evaluated: {', '.join(alternative_suppliers[:2])}\n"
            f"- Policy Status: {policy_status}\n\n"
            f"Write strictly 1-2 factual sentences."
        )

        try:
            res = await groq_provider.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=85,
                temperature=0.2,
            )
            text = res.get("content", "").strip()
            if text and len(text.split()) <= 45:
                return text
        except Exception as e:
            logger.warning("Groq explanation generation exception: %s. Using fallback.", e)

        return (
            f"Selected {primary_supplier} at ₹{unit_price:.2f}/unit ({lead_time_days}d lead time) "
            f"delivering ₹{net_savings:,.2f} net savings while satisfying capacity and policy bounds."
        )


# Singleton instances
supervisor_agent = SupervisorOrchestrator()
buyer_procurement_agent = BuyerProcurementAgent()
negotiation_agent = NegotiationAgent()
supply_intelligence_agent = SupplyIntelligenceAgent()
explanation_agent = ExplanationAgent()
