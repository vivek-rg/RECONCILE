"""Supplier Performance Scorecard, Health Evaluation, and MCDA Priority Engine.

Determines supplier priority tiers, historical OTIF metrics, health classifications,
concentration exposure, and multi-factor switching cost impact.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone


class SupplierScorecardEngine:
    """Enterprise domain service for supplier evaluation and MCDA ranking."""

    @staticmethod
    def evaluate_supplier_health(
        otif_rate_percent: float,
        quality_rejection_rate_percent: float,
        financial_stability_score: float = 90.0,
        has_active_disruption: bool = False,
    ) -> tuple[str, List[str]]:
        """Determines supplier health status ('healthy', 'watch', 'at_risk') using transparent business rules."""
        reasons = []
        status = "healthy"

        if has_active_disruption:
            status = "at_risk"
            reasons.append("Active logistics or regional disruption signal detected")

        if otif_rate_percent < 85.0:
            status = "at_risk"
            reasons.append(f"On-Time In-Full rate critical ({otif_rate_percent:.1f}% < 85.0%)")
        elif otif_rate_percent < 95.0:
            if status != "at_risk":
                status = "watch"
            reasons.append(f"OTIF below target benchmark ({otif_rate_percent:.1f}% vs 95.0% target)")

        if quality_rejection_rate_percent > 5.0:
            status = "at_risk"
            reasons.append(f"Excessive quality rejection rate ({quality_rejection_rate_percent:.1f}% > 5.0%)")
        elif quality_rejection_rate_percent > 2.0:
            if status != "at_risk":
                status = "watch"
            reasons.append(f"Quality rejection elevated ({quality_rejection_rate_percent:.1f}% > 2.0%)")

        if financial_stability_score < 70.0:
            if status != "at_risk":
                status = "watch"
            reasons.append(f"Commercial financial stability index degraded ({financial_stability_score:.1f}/100)")

        if not reasons:
            reasons.append("All metrics within optimal enterprise SLA thresholds (OTIF ≥ 95%, Rejection ≤ 2%)")

        return status, reasons

    @classmethod
    def recalculate_mcda_rankings(
        cls,
        suppliers: List[Dict[str, Any]],
        weights: Dict[str, float],
    ) -> List[Dict[str, Any]]:
        """Recalculates supplier rankings using Multi-Criteria Decision Analysis (MCDA).
        
        Supported weights:
        - weight_price: Higher is better when price is lower.
        - weight_reliability: Higher reliability score is better.
        - weight_lead_time: Shorter lead time is better.
        - weight_capacity: Larger monthly capacity is better.
        - weight_quality: Higher quality rating is better.
        - weight_logistics: Lower logistics cost is better.
        - weight_risk: Lower risk score (or higher financial stability) is better.
        - weight_switching_cost: Lower switching cost is better.
        """
        if not suppliers:
            return []

        # Normalize weights to sum to 1.0
        total_w = sum(max(0.0, float(v)) for v in weights.values())
        if total_w <= 0:
            total_w = 1.0
        norm_w = {k: max(0.0, float(v)) / total_w for k, v in weights.items()}

        # Extract min and max ranges for normalization
        prices = [float(s.get("unit_price", 1000.0)) for s in suppliers]
        lead_times = [float(s.get("lead_time_days", 7)) for s in suppliers]
        reliabilities = [float(s.get("reliability_score", 0.95)) for s in suppliers]
        capacities = [float(s.get("monthly_capacity", 100000.0)) for s in suppliers]
        qualities = [float(s.get("quality_rating", 90.0)) for s in suppliers]
        logistics = [float(s.get("logistics_cost", 15.0)) for s in suppliers]
        switching_costs = [float(s.get("switching_cost", 50000.0)) for s in suppliers]

        min_p, max_p = min(prices), max(prices)
        min_lt, max_lt = min(lead_times), max(lead_times)
        min_rel, max_rel = min(reliabilities), max(reliabilities)
        min_cap, max_cap = min(capacities), max(capacities)
        min_q, max_q = min(qualities), max(qualities)
        min_log, max_log = min(logistics), max(logistics)
        min_sc, max_sc = min(switching_costs), max(switching_costs)

        evaluated = []
        for s in suppliers:
            p = float(s.get("unit_price", 1000.0))
            lt = float(s.get("lead_time_days", 7))
            rel = float(s.get("reliability_score", 0.95))
            cap = float(s.get("monthly_capacity", 100000.0))
            q = float(s.get("quality_rating", 90.0))
            log_c = float(s.get("logistics_cost", 15.0))
            sc = float(s.get("switching_cost", 50000.0))

            # Scores out of 100
            score_price = 100.0 if max_p == min_p else ((max_p - p) / (max_p - min_p)) * 100.0
            score_lt = 100.0 if max_lt == min_lt else ((max_lt - lt) / (max_lt - min_lt)) * 100.0
            score_rel = 100.0 if max_rel == min_rel else ((rel - min_rel) / (max_rel - min_rel)) * 100.0
            score_cap = 100.0 if max_cap == min_cap else ((cap - min_cap) / (max_cap - min_cap)) * 100.0
            score_q = 100.0 if max_q == min_q else ((q - min_q) / (max_q - min_q)) * 100.0
            score_log = 100.0 if max_log == min_log else ((max_log - log_c) / (max_log - min_log)) * 100.0
            score_sc = 100.0 if max_sc == min_sc else ((max_sc - sc) / (max_sc - min_sc)) * 100.0
            score_risk = float(s.get("financial_stability_score", 90.0))

            composite = (
                norm_w.get("weight_price", 0.3) * score_price
                + norm_w.get("weight_reliability", 0.25) * score_rel
                + norm_w.get("weight_lead_time", 0.15) * score_lt
                + norm_w.get("weight_capacity", 0.10) * score_cap
                + norm_w.get("weight_quality", 0.10) * score_q
                + norm_w.get("weight_logistics", 0.05) * score_log
                + norm_w.get("weight_risk", 0.05) * score_risk
                + norm_w.get("weight_switching_cost", 0.0) * score_sc
            )

            item = dict(s)
            item["score_price"] = round(score_price, 1)
            item["score_lead_time"] = round(score_lt, 1)
            item["score_reliability"] = round(score_rel, 1)
            item["score_capacity"] = round(score_cap, 1)
            item["score_quality"] = round(score_q, 1)
            item["composite_score"] = round(composite, 2)
            evaluated.append(item)

        # Sort descending by composite score
        evaluated.sort(key=lambda x: x["composite_score"], reverse=True)

        # Assign tier ranks and deterministic explanation
        tier_labels = ["Primary (Tier 1)", "Secondary (Tier 2)", "Tertiary (Tier 3)", "Backup (Tier 4)"]
        for idx, item in enumerate(evaluated):
            item["priority_tier"] = idx + 1
            item["tier_label"] = tier_labels[idx] if idx < len(tier_labels) else f"Tier {idx+1}"
            
            top_drivers = []
            if item["score_price"] >= 80:
                top_drivers.append("competitive landed pricing")
            if item["score_reliability"] >= 80:
                top_drivers.append("high historical reliability")
            if item["score_lead_time"] >= 80:
                top_drivers.append("short delivery lead-time")
            if item["score_quality"] >= 80:
                top_drivers.append("exceptional quality compliance")

            driver_str = ", ".join(top_drivers) if top_drivers else "balanced operational criteria"
            item["priority_reason"] = (
                f"Ranked #{idx + 1} with score {item['composite_score']:.1f}/100 based on {driver_str} "
                f"under active weighting profile."
            )

        return evaluated

    @staticmethod
    def calculate_spend_concentration(
        allocations: List[Dict[str, Any]],
        threshold_percent: float = 70.0,
    ) -> Dict[str, Any]:
        """Calculates supplier spend and volume concentration with single-source risk warnings."""
        total_spend = sum(float(a.get("spend", 0.0)) for a in allocations)
        total_volume = sum(float(a.get("volume", 0.0)) for a in allocations)

        breakdown = []
        is_high_risk = False
        highest_supplier = None
        max_concentration = 0.0

        for a in allocations:
            spend = float(a.get("spend", 0.0))
            vol = float(a.get("volume", 0.0))
            spend_pct = round((spend / total_spend * 100.0), 1) if total_spend > 0 else 0.0
            vol_pct = round((vol / total_volume * 100.0), 1) if total_volume > 0 else 0.0

            if spend_pct > max_concentration:
                max_concentration = spend_pct
                highest_supplier = a.get("supplier_name", "Unknown")

            if spend_pct >= threshold_percent:
                is_high_risk = True

            breakdown.append({
                "supplier_name": a.get("supplier_name", "Unknown"),
                "supplier_profile_id": a.get("supplier_profile_id"),
                "spend": spend,
                "spend_percent": spend_pct,
                "volume": vol,
                "volume_percent": vol_pct,
                "is_single_source_threat": spend_pct >= threshold_percent,
            })

        return {
            "total_spend": round(total_spend, 2),
            "total_volume": round(total_volume, 2),
            "is_high_concentration": is_high_risk,
            "max_concentration_percent": max_concentration,
            "dominant_supplier": highest_supplier,
            "threshold_percent": threshold_percent,
            "breakdown": breakdown,
        }
