"""Indian Logistics & Lead-Time Estimation Service.

Provides transparent, defensible domestic logistics and lead-time calculations:
1. Deconstructs lead time into:
   - Production / Procurement prep time
   - Dispatch readiness buffer
   - Estimated transit time (National Highway road corridors)
   - Receiving / QA buffer
   - Total estimated delivery lead time (business vs calendar days)
2. Geodesic distance calculation with explicit National Highway corridor factor.
3. Domestic Indian freight and GST (18%) calculations.
4. Rigorous provenance and confidence disclosures (never claims unverified live carrier data).
"""

import math
from typing import Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field


class DeliveryLeadTimeBreakdown(BaseModel):
    production_prep_days: int = Field(description="Supplier production/procurement preparation time in business days")
    dispatch_readiness_days: int = Field(description="Warehouse staging, batch packing, and dispatch preparation time")
    estimated_transit_days: int = Field(description="Estimated highway transit duration in Indian business days")
    receiving_buffer_days: int = Field(default=1, description="Buyer incoming receiving, dock staging, and QA inspection buffer")
    total_delivery_lead_time_days: int = Field(description="End-to-end total delivery lead time in business days")
    total_calendar_days_approx: int = Field(description="Approximate calendar days including weekends and non-working days")
    is_stock_ready: bool = Field(description="True if component stock on hand covers the requested batch quantity")
    day_count_convention: str = "Indian Business Days (Monday to Saturday, excluding gazetted holidays)"


class LogisticsEstimate(BaseModel):
    origin_city: str
    origin_state: str
    origin_pin_code: Optional[str] = None
    destination_name: str
    destination_city: str
    destination_state: str
    destination_pin_code: Optional[str] = None
    geodesic_distance_km: float
    estimated_road_distance_km: float
    transport_mode: str
    lead_time_breakdown: DeliveryLeadTimeBreakdown
    unit_freight_inr: float
    unit_insurance_inr: float
    total_freight_inr: float
    gst_rate_percent: float = 18.0
    gst_amount_inr: float
    total_logistics_cost_inr: float
    estimation_model: str
    confidence_level: str  # "high" | "medium" | "insufficient_data"
    disclaimer: str


class IndianLogisticsService:
    # Average Indian National Highway (NH) corridor tortuosity factor
    # Road highway distance is typically 1.25x to 1.30x straight-line geodesic distance
    ROAD_CORRIDOR_FACTOR = 1.28

    # Heavy Commercial Vehicle (HCV) freight speed assumptions on Indian corridors
    # Typically 300 to 450 km per 24h driving window under Indian road regulations
    AVG_KM_PER_TRANSIT_DAY = 380.0

    @staticmethod
    def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculates great-circle distance between two GPS coordinates in kilometers."""
        if lat1 == lat2 and lon1 == lon2:
            return 0.0
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (
            math.sin(dlat / 2.0) ** 2
            + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2.0) ** 2
        )
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        return round(R * c, 1)

    @classmethod
    def estimate_road_distance_km(cls, geodesic_km: float) -> float:
        """Estimates actual highway road distance from geodesic straight-line distance."""
        if geodesic_km <= 2.0:
            return geodesic_km
        if geodesic_km < 40.0:
            return round(geodesic_km * 1.15, 1)  # Intra-city
        return round(geodesic_km * cls.ROAD_CORRIDOR_FACTOR, 1)

    @classmethod
    def calculate_transit_days(cls, road_km: float) -> int:
        """Estimates transit duration in Indian business days based on road distance."""
        if road_km <= 50.0:
            # Same industrial hub / intra-city delivery
            return 1
        elif road_km <= 350.0:
            # Intra-state / adjacent district corridor (e.g. Hosur to Chennai, Pune to Mumbai)
            return 2
        elif road_km <= 900.0:
            # Regional manufacturing corridor (e.g. Bengaluru to Chennai, Hyderabad to Pune)
            return 3
        elif road_km <= 1600.0:
            # Multi-state National Highway corridor (e.g. Sanand to Bengaluru, Delhi to Hyderabad)
            return 4
        elif road_km <= 2400.0:
            # Cross-country long haul (e.g. Noida to Sriperumbudur, Kolkata to Bengaluru)
            return 5
        else:
            return 6

    @classmethod
    def compute_lead_time_breakdown(
        cls,
        base_production_days: int,
        stock_on_hand: float,
        requested_quantity: float,
        transit_days: int,
        receiving_buffer_days: int = 1,
    ) -> DeliveryLeadTimeBreakdown:
        """Deconstructs lead time without double-counting."""
        # 1. Stock check: If stock on hand >= requested quantity, production prep is 0
        is_stock_ready = (stock_on_hand >= requested_quantity)
        prod_days = 0 if is_stock_ready else max(1, base_production_days)

        # 2. Dispatch readiness:
        # If in stock: 1 business day for batch picking, packaging, and dispatch inspection
        # If made to order: 1 business day after production for final staging
        dispatch_days = 1 if is_stock_ready else 1

        # 3. Transit days
        t_days = max(1, transit_days)

        # 4. Receiving buffer (incoming inspection at buyer dock)
        recv_days = max(1, receiving_buffer_days)

        total_biz_days = prod_days + dispatch_days + t_days + recv_days

        # Convert business days to approximate calendar days (adding ~1 day per 5 business days for Sunday)
        weekend_days = math.ceil(total_biz_days / 6.0)
        approx_calendar_days = total_biz_days + weekend_days

        return DeliveryLeadTimeBreakdown(
            production_prep_days=prod_days,
            dispatch_readiness_days=dispatch_days,
            estimated_transit_days=t_days,
            receiving_buffer_days=recv_days,
            total_delivery_lead_time_days=total_biz_days,
            total_calendar_days_approx=approx_calendar_days,
            is_stock_ready=is_stock_ready,
        )

    @classmethod
    def estimate_logistics(
        cls,
        origin_city: str,
        origin_state: str,
        origin_lat: float,
        origin_lng: float,
        destination_name: str,
        destination_city: str,
        destination_state: str,
        destination_lat: float,
        destination_lng: float,
        base_production_days: int,
        stock_on_hand: float,
        requested_quantity: float,
        base_unit_price: float,
        base_logistics_rate_per_unit: float = 15.0,
        origin_pin_code: Optional[str] = None,
        destination_pin_code: Optional[str] = None,
        receiving_buffer_days: int = 1,
    ) -> LogisticsEstimate:
        """Calculates comprehensive location-aware logistics and lead time."""
        # Validate coordinates
        has_valid_coords = (
            origin_lat != 0.0 and origin_lng != 0.0 and
            destination_lat != 0.0 and destination_lng != 0.0
        )

        if not has_valid_coords:
            geodesic_km = 800.0  # Fallback average domestic haul
            road_km = 1000.0
            confidence = "insufficient_data"
            model_info = "Fallback Indian national average distance model (Coordinates unverified)"
        else:
            geodesic_km = cls.haversine_km(origin_lat, origin_lng, destination_lat, destination_lng)
            road_km = cls.estimate_road_distance_km(geodesic_km)
            confidence = "high"
            model_info = f"National Highway Road Corridor Model (Geodesic {geodesic_km} km × {cls.ROAD_CORRIDOR_FACTOR} factor)"

        transit_days = cls.calculate_transit_days(road_km)

        lead_breakdown = cls.compute_lead_time_breakdown(
            base_production_days=base_production_days,
            stock_on_hand=stock_on_hand,
            requested_quantity=requested_quantity,
            transit_days=transit_days,
            receiving_buffer_days=receiving_buffer_days,
        )

        # Dynamic freight cost based on road distance
        # Base unit freight scaled by road corridor distance (normalized against 800 km reference distance)
        dist_multiplier = max(0.65, min(2.40, road_km / 800.0))
        unit_freight = round(base_logistics_rate_per_unit * dist_multiplier, 2)
        unit_insurance = round(base_unit_price * 0.005, 2)  # 0.5% standard transit insurance

        total_freight = round(unit_freight * requested_quantity, 2)
        gst_amount = round(total_freight * 0.18, 2)
        total_logistics_cost = round(total_freight + gst_amount, 2)

        transport_mode = (
            "Dedicated Local Freight Van" if road_km <= 50.0
            else ("Intercity Express HCV Truckload" if road_km <= 900.0 else "Interstate Heavy Freight Highway Corridor")
        )

        disclaimer = (
            "Transit and lead-time estimates are computed using RECONCILE Indian National Highway Corridor models. "
            "Actual delivery times may vary with state border logistics checkposts and monsoon weather conditions. "
            "No third-party telematics or live carrier API is currently connected."
        )

        return LogisticsEstimate(
            origin_city=origin_city,
            origin_state=origin_state,
            origin_pin_code=origin_pin_code,
            destination_name=destination_name,
            destination_city=destination_city,
            destination_state=destination_state,
            destination_pin_code=destination_pin_code,
            geodesic_distance_km=geodesic_km,
            estimated_road_distance_km=road_km,
            transport_mode=transport_mode,
            lead_time_breakdown=lead_breakdown,
            unit_freight_inr=unit_freight,
            unit_insurance_inr=unit_insurance,
            total_freight_inr=total_freight,
            gst_rate_percent=18.0,
            gst_amount_inr=gst_amount,
            total_logistics_cost_inr=total_logistics_cost,
            estimation_model=model_info,
            confidence_level=confidence,
            disclaimer=disclaimer,
        )
