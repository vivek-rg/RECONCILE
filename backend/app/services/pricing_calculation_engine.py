"""Deterministic Pricing and Commercial Calculation Engine.

CRITICAL ARCHITECTURAL BOUNDARY:
Zero LLM hallucination of financial or commercial calculations.
All calculations for volume tiers, percentage/fixed discounts, logistics,
packaging, insurance, taxes, currency conversion, and landed cost are computed
deterministically with exact floating-point rounding (2 decimal places).
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class VolumeTier:
    min_quantity: float
    max_quantity: Optional[float]
    unit_price: float
    discount_percent: float = 0.0


@dataclass
class LandedCostBreakdown:
    base_unit_price: float
    effective_unit_price: float
    quantity: float
    subtotal: float
    discount_amount: float
    discounted_subtotal: float
    logistics_total: float
    packaging_total: float
    insurance_total: float
    tax_rate_percent: float
    tax_amount: float
    total_landed_cost: float
    effective_landed_unit_cost: float
    currency: str
    exchange_rate: float
    applied_tier_label: Optional[str] = None


class PricingCalculationEngine:
    """Enterprise domain service for deterministic commercial and landed cost calculations."""

    @staticmethod
    def resolve_tier_price(
        base_unit_price: float,
        quantity: float,
        volume_tiers: Optional[List[Dict[str, Any]]] = None,
    ) -> tuple[float, Optional[str]]:
        """Finds applicable unit price from volume discount tiers.
        
        Example tiers:
        - 100 to 999: ₹850
        - 1,000 to 9,999: ₹820
        - 10,000+: ₹790
        """
        if not volume_tiers:
            return round(base_unit_price, 2), None

        sorted_tiers = sorted(volume_tiers, key=lambda t: float(t.get("min_quantity", 0)))
        matched_price = base_unit_price
        matched_label = None

        for tier in sorted_tiers:
            min_q = float(tier.get("min_quantity", 0))
            max_q = tier.get("max_quantity")
            max_q_val = float(max_q) if max_q is not None else float("inf")

            if min_q <= quantity <= max_q_val:
                matched_price = float(tier.get("unit_price", base_unit_price))
                max_str = f"{int(max_q_val):,}" if max_q_val != float("inf") else "and above"
                matched_label = f"Tier: {int(min_q):,} - {max_str} units @ ₹{matched_price:,.2f}"
                break

        return round(matched_price, 2), matched_label

    @classmethod
    def calculate_landed_cost(
        cls,
        quantity: float,
        base_unit_price: float,
        volume_tiers: Optional[List[Dict[str, Any]]] = None,
        discount_percent: float = 0.0,
        fixed_discount: float = 0.0,
        early_payment_discount_percent: float = 0.0,
        logistics_per_unit: float = 0.0,
        logistics_fixed: float = 0.0,
        packaging_per_unit: float = 0.0,
        insurance_per_unit: float = 0.0,
        tax_rate_percent: float = 18.0,
        currency: str = "INR",
        exchange_rate_to_inr: float = 1.0,
    ) -> LandedCostBreakdown:
        """Computes complete landed cost breakdown.
        
        Formula:
        1. Effective unit price = Tier unit price
        2. Subtotal = Quantity * Effective unit price
        3. Total discount = Subtotal * (discount_percent + early_payment_discount)% + fixed_discount
        4. Discounted subtotal = Subtotal - Total discount
        5. Logistics = (logistics_per_unit * Quantity) + logistics_fixed
        6. Packaging = packaging_per_unit * Quantity
        7. Insurance = insurance_per_unit * Quantity
        8. Taxable base = Discounted subtotal + Packaging (standard GST rules)
        9. Tax = Taxable base * (tax_rate_percent / 100)
        10. Landed cost = Discounted subtotal + Logistics + Packaging + Insurance + Tax
        11. Effective landed unit cost = Landed cost / Quantity
        """
        qty = max(1.0, float(quantity))
        effective_price, tier_label = cls.resolve_tier_price(base_unit_price, qty, volume_tiers)

        subtotal = round(qty * effective_price, 2)

        # Commercial Discounts
        total_discount_pct = max(0.0, min(100.0, float(discount_percent) + float(early_payment_discount_percent)))
        percent_disc_amt = round(subtotal * (total_discount_pct / 100.0), 2)
        total_discount = min(subtotal, round(percent_disc_amt + max(0.0, float(fixed_discount)), 2))
        discounted_subtotal = round(subtotal - total_discount, 2)

        # Logistics & Packaging
        logistics_total = round((float(logistics_per_unit) * qty) + float(logistics_fixed), 2)
        packaging_total = round(float(packaging_per_unit) * qty, 2)
        insurance_total = round(float(insurance_per_unit) * qty, 2)

        # Tax calculation
        taxable_amount = discounted_subtotal + packaging_total
        tax_amount = round(taxable_amount * (max(0.0, float(tax_rate_percent)) / 100.0), 2)

        # Final Landed Cost
        total_landed = round(discounted_subtotal + logistics_total + packaging_total + insurance_total + tax_amount, 2)
        effective_landed_unit = round(total_landed / qty, 2)

        return LandedCostBreakdown(
            base_unit_price=round(base_unit_price, 2),
            effective_unit_price=effective_price,
            quantity=qty,
            subtotal=subtotal,
            discount_amount=total_discount,
            discounted_subtotal=discounted_subtotal,
            logistics_total=logistics_total,
            packaging_total=packaging_total,
            insurance_total=insurance_total,
            tax_rate_percent=round(tax_rate_percent, 2),
            tax_amount=tax_amount,
            total_landed_cost=total_landed,
            effective_landed_unit_cost=effective_landed_unit,
            currency=currency,
            exchange_rate=exchange_rate_to_inr,
            applied_tier_label=tier_label,
        )

    @classmethod
    def calculate_switching_cost(
        cls,
        qualification_cost: float = 15000.0,
        tooling_cost: float = 20000.0,
        logistics_setup: float = 5000.0,
        testing_certification: float = 10000.0,
        contract_termination: float = 0.0,
        inventory_transition: float = 0.0,
    ) -> Dict[str, float]:
        """Calculates itemized switching cost for onboarding an alternative supplier."""
        total = round(
            qualification_cost
            + tooling_cost
            + logistics_setup
            + testing_certification
            + contract_termination
            + inventory_transition,
            2,
        )
        return {
            "qualification_cost": round(qualification_cost, 2),
            "tooling_cost": round(tooling_cost, 2),
            "logistics_setup": round(logistics_setup, 2),
            "testing_certification": round(testing_certification, 2),
            "contract_termination": round(contract_termination, 2),
            "inventory_transition": round(inventory_transition, 2),
            "total_switching_cost": total,
        }
