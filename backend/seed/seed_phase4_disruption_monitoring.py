"""Seed script for Phase 4 Disruption Intelligence & Supplier Risk Monitoring.

Initializes monitoring source configurations and executes the signal detection engine
to populate initial supplier disruption alerts into Supabase PostgreSQL.
"""

import os
import sys
from dotenv import load_dotenv

# Add parent path to allow app imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

load_dotenv()

from app.db.session import SessionLocal
from app.services.disruption_monitoring_service import (
    ensure_monitoring_sources,
    scan_and_ingest_supplier_signals,
    get_disruption_alerts,
)


def seed_phase4():
    db = SessionLocal()
    try:
        print("1. Seeding monitoring source configurations...")
        sources = ensure_monitoring_sources(db)
        print(f"   Seeded {len(sources)} telemetry sources.")

        print("2. Scanning and ingesting supplier signals for 'org-buyer-01'...")
        res = scan_and_ingest_supplier_signals(db, "org-buyer-01", auto_commit=True)
        print(f"   Signals scanned: {res.get('signals_scanned')}")
        print(f"   New alerts created: {res.get('new_alerts_created')}")
        print(f"   Existing alerts updated: {res.get('existing_alerts_updated')}")
        print(f"   Total active alerts: {res.get('total_active_alerts')}")

        print("3. Querying active disruption alerts...")
        alerts_data = get_disruption_alerts(db, "org-buyer-01", page=1, page_size=10)
        summary = alerts_data["summary"]
        print(f"   Critical Alerts: {summary['critical_alerts']}")
        print(f"   High Alerts: {summary['high_alerts']}")
        print(f"   Medium Alerts: {summary['medium_alerts']}")
        print(f"   Total Exposure: ${summary['total_financial_exposure_usd']:,.2f}")
        print("Phase 4 seeding completed successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_phase4()
