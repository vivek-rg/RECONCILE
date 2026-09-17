"""Deterministic Multi-Criteria Decision Analysis (MCDA) Scoring Formula.

FORMULA SPECIFICATION:
Combines 4 normalized dimensions with explicit weights:
1. Price Competitiveness (w_price = 0.35) -> lower is better
2. Lead Time Performance (w_lead_time = 0.25) -> lower is better
3. Historical Reliability (w_reliability = 0.25) -> higher is better
4. Geographic Proximity / Distance (w_distance = 0.15) -> lower is better

NOTE: Pure deterministic mathematical formula. Label clearly as a formula, NOT machine learning or AI.
"""

from typing import Dict, Any, List


DEFAULT_MCDA_WEIGHTS = {
    "price": 0.35,
    "lead_time": 0.25,
    "reliability": 0.25,
    "distance": 0.15,
}


def score_supplier_candidate(
    price: float,
    min_price: float,
    max_price: float,
    lead_time_days: int,
    min_lead_time: int,
    max_lead_time: int,
    reliability_score: float,
    distance_km: float,
    min_distance_km: float,
    max_distance_km: float,
    weights: Dict[str, float] = DEFAULT_MCDA_WEIGHTS,
) -> Dict[str, Any]:
    """Calculate normalized MCDA score (0.0 - 100.0) for a single candidate supplier."""
    # 1. Normalized Price Score (0 - 100, lower price -> higher score)
    price_span = max_price - min_price
    if price_span > 0:
        price_norm = 100.0 * (1.0 - ((price - min_price) / price_span))
    else:
        price_norm = 100.0

    # 2. Normalized Lead Time Score (0 - 100, lower lead time -> higher score)
    lt_span = max_lead_time - min_lead_time
    if lt_span > 0:
        lt_norm = 100.0 * (1.0 - ((lead_time_days - min_lead_time) / lt_span))
    else:
        lt_norm = 100.0

    # 3. Normalized Reliability Score (0 - 100)
    rel_norm = reliability_score * 100.0

    # 4. Normalized Distance Score (0 - 100, closer -> higher score)
    dist_span = max_distance_km - min_distance_km
    if dist_span > 0:
        dist_norm = 100.0 * (1.0 - ((distance_km - min_distance_km) / dist_span))
    else:
        dist_norm = 100.0

    w_p = weights.get("price", 0.35)
    w_lt = weights.get("lead_time", 0.25)
    w_rel = weights.get("reliability", 0.25)
    w_dist = weights.get("distance", 0.15)

    composite_score = (
        (w_p * price_norm) +
        (w_lt * lt_norm) +
        (w_rel * rel_norm) +
        (w_dist * dist_norm)
    )

    composite_score = round(max(0.0, min(100.0, composite_score)), 2)

    return {
        "composite_score": composite_score,
        "price_score": round(price_norm, 2),
        "lead_time_score": round(lt_norm, 2),
        "reliability_score": round(rel_norm, 2),
        "distance_score": round(dist_norm, 2),
        "weights": weights,
    }
