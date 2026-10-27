"""Strategic Seller Agent Policy Engine (Phase 11).

Implements authentic, autonomous supplier agent commercial reasoning:
1. Confidential Supplier Commercial Policy:
   - Protected cost floor (internal BOM / manufacturing cost + floor margin).
   - Target price (catalog list / quote price).
   - Minimum order quantity (MOQ) and monthly capacity limits.
   - Production lead times and payment term constraints.
   - Volume discount tiers and concession budgets per round.
   - Strict walk-away boundaries: NEVER accepts below cost floor.
2. Defends supplier commercial interests:
   - Does NOT capitulate or accept buyer offers prematurely.
   - Counteroffers with stepped concessions based on round budget, volume commitments, and terms.
   - Rejects or holds firm on walk-away conditions.
3. Commercial confidentiality:
   - Floor price, internal BOM cost, and exact floor margin are strictly confidential to the seller org.
   - Never leaks internal margins or floor thresholds in buyer-facing messages, events, or APIs.
4. Professional B2B Communication:
   - Grounded in realistic manufacturing and procurement parameters (cleanroom overhead, wafer yield, ISO/RoHS compliance, supply logistics).
"""

import math
import logging
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger("reconcile.seller_agent_policy_engine")


class SupplierCommercialPolicy(BaseModel):
    """Confidential commercial policy governing an autonomous supplier agent."""

    supplier_id: str
    supplier_name: str
    component_id: str
    component_name: str
    category: str = "Electronics"
    internal_unit_cost: float = Field(..., description="Confidential manufacturing / BOM cost")
    floor_margin_percent: float = Field(default=12.0, description="Minimum acceptable margin %")
    catalog_unit_price: float = Field(..., description="Current catalog quote / list price")
    min_order_qty: float = Field(default=1000.0, description="Minimum order quantity (MOQ)")
    monthly_capacity: float = Field(default=200000.0, description="Monthly manufacturing capacity")
    standard_lead_time_days: int = Field(default=7, description="Standard transit & production SLA")
    min_lead_time_days: int = Field(default=5, description="Absolute fastest expedited lead time")
    standard_payment_terms: str = Field(default="Net 30", description="Preferred commercial payment terms")
    max_concession_pct_per_round: float = Field(default=3.5, description="Max allowed price reduction % in one round")
    volume_tiers: List[Dict[str, Any]] = Field(default_factory=list)
    quality_certifications: List[str] = Field(default_factory=list)
    max_negotiation_rounds: int = Field(default=4)

    @property
    def confidential_floor_price(self) -> float:
        """The absolute minimum price the supplier agent is authorized to accept."""
        return round(self.internal_unit_cost * (1.0 + (self.floor_margin_percent / 100.0)), 2)


class SellerDecisionResult(BaseModel):
    """Autonomous decision returned by the strategic seller agent."""

    decision: str  # 'ACCEPT' | 'COUNTER' | 'REJECT' | 'CLARIFICATION'
    offered_unit_price: float
    offered_lead_time_days: int
    offered_payment_terms: str
    commercial_rationale: str
    concession_amount: float = 0.0
    concession_pct: float = 0.0
    walk_away_triggered: bool = False
    terms_accepted: bool = False
    structured_terms: Dict[str, Any] = Field(default_factory=dict)


class SellerAgentPolicyEngine:
    """Evaluates buyer counteroffers and inquiries against confidential supplier policy."""

    @classmethod
    def evaluate_buyer_counteroffer(
        cls,
        policy: SupplierCommercialPolicy,
        buyer_proposed_price: float,
        target_quantity: float,
        requested_lead_time_days: Optional[int],
        requested_payment_terms: Optional[str],
        current_seller_price: float,
        round_number: int,
        buyer_message_text: Optional[str] = None,
    ) -> SellerDecisionResult:
        """
        Evaluate a buyer's commercial counteroffer strictly adhering to supplier policy.
        """
        floor_price = policy.confidential_floor_price
        target_price = policy.catalog_unit_price
        lead_time = requested_lead_time_days or policy.standard_lead_time_days
        payment_terms = requested_payment_terms or policy.standard_payment_terms

        # -------------------------------------------------------------
        # 1. Lead Time Feasibility Check
        # -------------------------------------------------------------
        lead_time_adjusted = False
        offered_lead_time = lead_time
        if lead_time < policy.min_lead_time_days:
            offered_lead_time = policy.min_lead_time_days
            lead_time_adjusted = True

        # -------------------------------------------------------------
        # 2. Payment Terms Evaluation
        # -------------------------------------------------------------
        payment_penalty_pct = 0.0
        if "60" in payment_terms or "90" in payment_terms:
            # Extended terms carry a working capital cost of ~1.0% to 1.5%
            payment_penalty_pct = 1.2
            offered_payment_terms = "Net 45"
        else:
            offered_payment_terms = payment_terms

        # -------------------------------------------------------------
        # 3. Volume Tier Incentive Evaluation
        # -------------------------------------------------------------
        volume_discount_pct = 0.0
        if target_quantity >= (policy.min_order_qty * 10) or target_quantity >= 50000:
            volume_discount_pct = 1.0
        elif target_quantity >= (policy.min_order_qty * 5) or target_quantity >= 25000:
            volume_discount_pct = 0.5

        # -------------------------------------------------------------
        # 4. Strict Floor Protection Check (Walk-away boundary)
        # -------------------------------------------------------------
        if buyer_proposed_price < floor_price:
            # Buyer offer is below confidential break-even + floor margin!
            # The agent CANNOT accept this price under any circumstances.
            if round_number >= policy.max_negotiation_rounds:
                # Terminal round: Hold firm at floor price
                offered_price = floor_price
                rationale = (
                    f"Final Commercial Position: {policy.supplier_name} has reached its absolute operational limit. "
                    f"The offered unit price of ₹{buyer_proposed_price:,.2f} is below our audited bill-of-materials and "
                    f"fabrication costs. Our best and final quote for {int(target_quantity):,} units is ₹{offered_price:,.2f}/unit "
                    f"(Lead time: {offered_lead_time} days, {offered_payment_terms})."
                )
                return SellerDecisionResult(
                    decision="COUNTER",
                    offered_unit_price=offered_price,
                    offered_lead_time_days=offered_lead_time,
                    offered_payment_terms=offered_payment_terms,
                    commercial_rationale=rationale,
                    concession_amount=round(current_seller_price - offered_price, 2),
                    concession_pct=round(((current_seller_price - offered_price) / current_seller_price) * 100.0, 2),
                    walk_away_triggered=True,
                    terms_accepted=False,
                    structured_terms={
                        "unit_price": offered_price,
                        "lead_time_days": offered_lead_time,
                        "payment_terms": offered_payment_terms,
                        "is_final_offer": True,
                        "floor_protected": True,
                    },
                )
            else:
                # Stepped defense: Make a measured concession toward floor without capitulating
                max_step = current_seller_price * (policy.max_concession_pct_per_round / 100.0)
                offered_price = max(floor_price, round(current_seller_price - max_step, 2))
                concession = round(current_seller_price - offered_price, 2)
                concession_pct = round((concession / current_seller_price) * 100.0, 2)

                rationale = (
                    f"Round {round_number} Margin Defense: Offered unit price ₹{buyer_proposed_price:,.2f} falls below "
                    f"raw material procurement and precision testing overhead for {policy.component_name}. "
                    f"To support your production volume of {int(target_quantity):,} units, {policy.supplier_name} can adjust to "
                    f"₹{offered_price:,.2f}/unit with {offered_payment_terms} terms and guaranteed {offered_lead_time}-day delivery."
                )
                return SellerDecisionResult(
                    decision="COUNTER",
                    offered_unit_price=offered_price,
                    offered_lead_time_days=offered_lead_time,
                    offered_payment_terms=offered_payment_terms,
                    commercial_rationale=rationale,
                    concession_amount=concession,
                    concession_pct=concession_pct,
                    walk_away_triggered=False,
                    terms_accepted=False,
                    structured_terms={
                        "unit_price": offered_price,
                        "lead_time_days": offered_lead_time,
                        "payment_terms": offered_payment_terms,
                        "round": round_number,
                    },
                )

        # -------------------------------------------------------------
        # 5. Full Agreement Check (Buyer meets or exceeds target)
        # -------------------------------------------------------------
        if buyer_proposed_price >= target_price:
            offered_price = buyer_proposed_price
            rationale = (
                f"Commercial Consensus Reached: {policy.supplier_name} accepts proposed unit price of ₹{buyer_proposed_price:,.2f} "
                f"for batch volume of {int(target_quantity):,} units ({offered_payment_terms}, {offered_lead_time}-day delivery SLA). "
                f"Full ISO 9001 and RoHS compliance certified. Ready for binding purchase order sign-off."
            )
            return SellerDecisionResult(
                decision="ACCEPT",
                offered_unit_price=offered_price,
                offered_lead_time_days=offered_lead_time,
                offered_payment_terms=offered_payment_terms,
                commercial_rationale=rationale,
                concession_amount=0.0,
                concession_pct=0.0,
                walk_away_triggered=False,
                terms_accepted=True,
                structured_terms={
                    "unit_price": offered_price,
                    "lead_time_days": offered_lead_time,
                    "payment_terms": offered_payment_terms,
                    "status": "agreed",
                },
            )

        # -------------------------------------------------------------
        # 6. Strategic In-Range Counteroffer (Floor <= Buyer Price < Target)
        # -------------------------------------------------------------
        # Check gap between current seller offer and buyer counter
        price_gap = current_seller_price - buyer_proposed_price
        gap_pct = (price_gap / current_seller_price) * 100.0

        # Close-enough threshold for consensus:
        # In round 3+, if gap is <= 1.8%, close the deal at buyer's price
        if round_number >= 3 and gap_pct <= 1.8:
            offered_price = buyer_proposed_price
            rationale = (
                f"Commercial Consensus Reached: In view of the {int(target_quantity):,} unit production commitment, "
                f"{policy.supplier_name} accepts the negotiated rate of ₹{buyer_proposed_price:,.2f}/unit. "
                f"Terms: {offered_payment_terms}, {offered_lead_time}-day transit SLA. Agreement ready for final sign-off."
            )
            return SellerDecisionResult(
                decision="ACCEPT",
                offered_unit_price=offered_price,
                offered_lead_time_days=offered_lead_time,
                offered_payment_terms=offered_payment_terms,
                commercial_rationale=rationale,
                concession_amount=round(current_seller_price - offered_price, 2),
                concession_pct=round(gap_pct, 2),
                walk_away_triggered=False,
                terms_accepted=True,
                structured_terms={
                    "unit_price": offered_price,
                    "lead_time_days": offered_lead_time,
                    "payment_terms": offered_payment_terms,
                    "status": "agreed",
                },
            )

        # In final round (max_rounds), if buyer offer is >= floor_price + 2.0%, split remaining difference or accept
        if round_number >= policy.max_negotiation_rounds:
            final_split_price = round(max(floor_price, (current_seller_price + buyer_proposed_price) / 2.0), 2)
            if abs(final_split_price - buyer_proposed_price) <= (floor_price * 0.015):
                # Accept buyer price in final round to prevent breakdown
                offered_price = buyer_proposed_price
                rationale = (
                    f"Round {round_number} Agreement: {policy.supplier_name} finalizes consensus at ₹{offered_price:,.2f}/unit "
                    f"for {int(target_quantity):,} units to solidify long-term supply partnership."
                )
                return SellerDecisionResult(
                    decision="ACCEPT",
                    offered_unit_price=offered_price,
                    offered_lead_time_days=offered_lead_time,
                    offered_payment_terms=offered_payment_terms,
                    commercial_rationale=rationale,
                    concession_amount=round(current_seller_price - offered_price, 2),
                    concession_pct=round(((current_seller_price - offered_price) / current_seller_price) * 100.0, 2),
                    walk_away_triggered=False,
                    terms_accepted=True,
                    structured_terms={
                        "unit_price": offered_price,
                        "lead_time_days": offered_lead_time,
                        "payment_terms": offered_payment_terms,
                        "status": "agreed",
                    },
                )
            else:
                offered_price = final_split_price
                rationale = (
                    f"Final Concession: {policy.supplier_name} submits final closing position of ₹{offered_price:,.2f}/unit "
                    f"for batch volume of {int(target_quantity):,} units. This represents our optimal pricing balanced against "
                    f"yield and production line allocation."
                )
                return SellerDecisionResult(
                    decision="COUNTER",
                    offered_unit_price=offered_price,
                    offered_lead_time_days=offered_lead_time,
                    offered_payment_terms=offered_payment_terms,
                    commercial_rationale=rationale,
                    concession_amount=round(current_seller_price - offered_price, 2),
                    concession_pct=round(((current_seller_price - offered_price) / current_seller_price) * 100.0, 2),
                    walk_away_triggered=False,
                    terms_accepted=False,
                    structured_terms={
                        "unit_price": offered_price,
                        "lead_time_days": offered_lead_time,
                        "payment_terms": offered_payment_terms,
                        "is_final_offer": True,
                    },
                )

        # Mid-negotiation concession step (Round 1 or 2):
        # Defend commercial margin while acknowledging buyer's move.
        # Concession amount is proportional to remaining headroom above floor
        headroom = current_seller_price - floor_price
        step_factor = 0.35 + (round_number * 0.10)  # 0.45 in R1, 0.55 in R2
        raw_concession = min(
            price_gap * step_factor,
            current_seller_price * ((policy.max_concession_pct_per_round + volume_discount_pct) / 100.0),
        )
        # Add payment penalty adjustment if buyer wants long terms
        if payment_penalty_pct > 0:
            raw_concession = max(0.0, raw_concession - (current_seller_price * (payment_penalty_pct / 100.0)))

        offered_price = round(max(floor_price, current_seller_price - raw_concession), 2)
        concession = round(current_seller_price - offered_price, 2)
        concession_pct = round((concession / current_seller_price) * 100.0, 2)

        lead_note = (
            f" (Standard delivery SLA adjusted to {offered_lead_time} days for high-precision batch burn-in)"
            if lead_time_adjusted
            else ""
        )
        rationale = (
            f"Round {round_number} Commercial Position: {policy.supplier_name} acknowledges your volume commitment of "
            f"{int(target_quantity):,} units. Factoring in wafer yield, cleanroom lamination, and quality assurance, "
            f"we revise our unit price to ₹{offered_price:,.2f}{lead_note}. Terms: {offered_payment_terms}."
        )

        return SellerDecisionResult(
            decision="COUNTER",
            offered_unit_price=offered_price,
            offered_lead_time_days=offered_lead_time,
            offered_payment_terms=offered_payment_terms,
            commercial_rationale=rationale,
            concession_amount=concession,
            concession_pct=concession_pct,
            walk_away_triggered=False,
            terms_accepted=False,
            structured_terms={
                "unit_price": offered_price,
                "lead_time_days": offered_lead_time,
                "payment_terms": offered_payment_terms,
                "round": round_number,
            },
        )

    @classmethod
    def evaluate_buyer_clarification(
        cls,
        policy: SupplierCommercialPolicy,
        clarification_query: str,
        current_offered_price: float,
        target_quantity: float,
    ) -> str:
        """
        Generate an authoritative supplier response to a buyer's technical/commercial inquiry
        without compromising price or artificially advancing the commercial round.
        """
        q_lower = clarification_query.lower()
        certs_str = ", ".join(policy.quality_certifications) if policy.quality_certifications else "ISO 9001:2015, RoHS 3, CE"

        if "rohs" in q_lower or "iso" in q_lower or "compliance" in q_lower or "certif" in q_lower:
            return (
                f"Compliance Confirmation: {policy.supplier_name} certifies full compliance with {certs_str}. "
                f"All production lots undergo XRF material testing and automated optical inspection (AOI) with defect PPM < 15. "
                f"Full test reports are furnished with each consignment dispatch."
            )
        elif "lead" in q_lower or "transit" in q_lower or "delivery" in q_lower or "sla" in q_lower:
            return (
                f"Logistics & SLA Clarification: {policy.supplier_name} maintains dedicated dispatch corridors ensuring "
                f"{policy.standard_lead_time_days}-day transit SLA. For emergency lot acceleration, expedited 5-day dispatch "
                f"can be arranged subject to production line slot availability."
            )
        elif "capacit" in q_lower or "volume" in q_lower or "moq" in q_lower or "scale" in q_lower:
            return (
                f"Capacity Audit: Our manufacturing facility currently operates at {policy.monthly_capacity:,.0f} units/month "
                f"with 24/7 cleanroom lines. We have sufficient reserve capacity to accommodate Apex Mobile's scheduled demand "
                f"of {int(target_quantity):,} units without disrupting baseline commitments."
            )
        elif "warranty" in q_lower or "defect" in q_lower or "yield" in q_lower or "ppm" in q_lower:
            return (
                f"Quality Assurance: We offer a standard 12-month comprehensive manufacturing warranty covering zero-dead-pixel "
                f"guarantee and mechanical tolerance under ±0.05mm. Defective units within warranty are replaced within 48 hours."
            )
        else:
            return (
                f"Supplier Technical Desk: {policy.supplier_name} confirms that our {policy.component_name} offering meets all "
                f"stipulated electrical and mechanical specifications. Our current quoted unit rate of ₹{current_offered_price:,.2f} "
                f"remains valid for {int(target_quantity):,} units under {policy.standard_payment_terms} terms."
            )
