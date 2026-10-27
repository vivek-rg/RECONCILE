"""Live Open-Meteo API severe weather signal poller.

Provenance: 'real' (live meteorological data from Open-Meteo).
Checks coordinates of active suppliers for severe weather conditions (high winds, extreme precipitation).
Creates disruption_events rows when severity thresholds are exceeded.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import SessionLocal
from app.models.supplier import Supplier
from app.models.disruption_event import DisruptionEvent
from app.models.audit_log import AuditLog


async def fetch_weather_forecast(lat: float, lng: float) -> Optional[Dict[str, Any]]:
    """Fetch 24-hour meteorological forecast for a specific coordinate via Open-Meteo."""
    url = settings.OPEN_METEO_API_URL
    params = {
        "latitude": lat,
        "longitude": lng,
        "hourly": "temperature_2m,precipitation,wind_speed_10m",
        "forecast_days": 2,
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            if response.status_code == 200:
                return response.json()
    except Exception as e:
        print(f"Weather API fetch failed for ({lat}, {lng}): {e}")
    return None


def evaluate_weather_severity(hourly_data: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate weather severity deterministically against configured thresholds."""
    wind_speeds = hourly_data.get("wind_speed_10m", [])
    precipitations = hourly_data.get("precipitation", [])

    max_wind = max(wind_speeds) if wind_speeds else 0.0
    total_precip = sum(precipitations) if precipitations else 0.0

    severity = "low"
    is_severe = False

    if max_wind >= settings.WEATHER_SEVERITY_WIND_THRESHOLD_KMH or total_precip >= settings.WEATHER_SEVERITY_PRECIPITATION_MM:
        severity = "critical"
        is_severe = True
    elif max_wind >= (settings.WEATHER_SEVERITY_WIND_THRESHOLD_KMH * 0.75) or total_precip >= (settings.WEATHER_SEVERITY_PRECIPITATION_MM * 0.6):
        severity = "high"
        is_severe = True
    elif max_wind >= 45.0 or total_precip >= 30.0:
        severity = "medium"

    return {
        "is_severe": is_severe,
        "severity": severity,
        "max_wind_kmh": round(max_wind, 1),
        "total_precip_mm": round(total_precip, 1),
    }


async def poll_weather_signals(db: Optional[Session] = None, force_supplier_id: Optional[str] = None) -> List[DisruptionEvent]:
    """Poll severe weather for suppliers and create disruption_events if severe conditions exist."""
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    events_created = []
    try:
        query = db.query(Supplier).filter(Supplier.status == "active")
        if force_supplier_id:
            query = query.filter(Supplier.id == force_supplier_id)
        suppliers = query.all()

        for supp in suppliers:
            forecast = await fetch_weather_forecast(supp.lat, supp.lng)
            if not forecast or "hourly" not in forecast:
                continue

            assessment = evaluate_weather_severity(forecast["hourly"])

            # If severe or critical, record disruption event
            if assessment["is_severe"] or assessment["severity"] in ["high", "critical"]:
                now = datetime.now(timezone.utc)
                event = DisruptionEvent(
                    title=f"Severe Weather Alert: {supp.name} ({supp.location})",
                    type="disruption",
                    severity=assessment["severity"],
                    source="open_meteo",
                    location_lat=supp.lat,
                    location_lng=supp.lng,
                    radius_km=150.0,
                    raw_payload_json={
                        "supplier_id": supp.id,
                        "supplier_name": supp.name,
                        "location": supp.location,
                        "max_wind_kmh": assessment["max_wind_kmh"],
                        "total_precip_mm": assessment["total_precip_mm"],
                    },
                    detected_at=now,
                    data_provenance="real"
                )
                db.add(event)
                db.flush()

                audit = AuditLog(
                    event_id=event.id,
                    actor="WEATHER_CLIENT",
                    description=f"Detected real severe weather ({assessment['severity']}) near {supp.name} ({supp.location}): Wind {assessment['max_wind_kmh']} km/h, Precip {assessment['total_precip_mm']} mm.",
                    timestamp=now
                )
                db.add(audit)
                events_created.append(event)

        db.commit()
        return events_created
    finally:
        if close_db:
            db.close()
