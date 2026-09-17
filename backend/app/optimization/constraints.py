"""Constraint checking and candidate qualification filters for sourcing optimization."""

from typing import List, Dict, Any, Optional
from app.intelligence.risk_engine import haversine_distance_km


def filter_qualified_suppliers(
    candidate_suppliers: List[Dict[str, Any]],
    disrupted_location: Optional[Dict[str, float]],
    disruption_radius_km: float,
    required_product_id: str,
    max_lead_time_days: int = 30,
) -> List[Dict[str, Any]]:
    """Filter backup candidates eliminating common-cause risk and ineligible vendors.

    CRITICAL RULE:
    Backup suppliers within the disruption radius of the affected supplier are explicitly excluded
    to prevent recommending a backup exposed to the exact same severe weather / port shutdown.
    """
    qualified = []
    for cand in candidate_suppliers:
        # Check active status
        if cand.get("status") != "active":
            continue

        # Common-cause geographic risk elimination
        if disrupted_location and "lat" in disrupted_location and "lng" in disrupted_location:
            dist_to_epicenter = haversine_distance_km(
                disrupted_location["lat"],
                disrupted_location["lng"],
                cand["lat"],
                cand["lng"]
            )
            cand["distance_from_disruption_km"] = round(dist_to_epicenter, 1)
            # If candidate is inside the disruption blast radius, exclude them
            if dist_to_epicenter <= disruption_radius_km:
                continue

        # Verify product availability and lead time
        prod_match = None
        for p in cand.get("products", []):
            if p["product_id"] == required_product_id:
                prod_match = p
                break

        if not prod_match:
            continue

        if prod_match["lead_time_days"] > max_lead_time_days:
            continue

        cand_copy = dict(cand)
        cand_copy["matched_product"] = prod_match
        qualified.append(cand_copy)

    return qualified
