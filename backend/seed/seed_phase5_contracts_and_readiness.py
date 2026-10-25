"""Idempotent seed script for Enterprise Contracts, Shipments, and Priority Weights.

Populates necessary enterprise baseline records directly into Supabase PostgreSQL
if not already present, ensuring full test readiness without deleting existing data.
"""

import uuid
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.enterprise import (
    Organization,
    Component,
    SupplierProfile,
    EnterpriseContract,
    EnterprisePurchaseOrder,
    Shipment,
    PriorityWeights,
)


def seed_contracts_and_readiness():
    db: Session = SessionLocal()
    try:
        buyer_org = db.query(Organization).filter(Organization.type == "buyer").first()
        if not buyer_org:
            print("Buyer organization not found. Skipping.")
            return

        buyer_id = str(buyer_org.id)
        print(f"Checking contracts and shipments for Buyer Org: {buyer_org.name} ({buyer_id})")

        # 1. Seed PriorityWeights if not present
        weights = db.query(PriorityWeights).filter(PriorityWeights.org_id == buyer_id).first()
        if not weights:
            print("Seeding PriorityWeights...")
            weights = PriorityWeights(
                org_id=buyer_id,
                weight_price=0.35,
                weight_reliability=0.25,
                weight_lead_time=0.15,
                weight_capacity=0.10,
                weight_quality=0.10,
                weight_logistics=0.05,
                weight_risk=0.00,
                weight_switching_cost=0.00,
            )
            db.add(weights)
            db.commit()
            print("PriorityWeights seeded.")

        # 2. Seed Enterprise Contracts if less than 2
        contracts_count = db.query(EnterpriseContract).filter(EnterpriseContract.buyer_org_id == buyer_id).count()
        if contracts_count < 2:
            print(f"Existing contracts count: {contracts_count}. Seeding enterprise contracts...")
            suppliers = db.query(SupplierProfile).all()
            components = db.query(Component).all()

            if len(suppliers) >= 2 and len(components) >= 2:
                supp1 = suppliers[0]
                supp2 = suppliers[1]
                comp1 = components[0]
                comp2 = components[1]

                seller_org_1 = supp1.seller_org_id or buyer_id
                seller_org_2 = supp2.seller_org_id or buyer_id

                ctr1 = EnterpriseContract(
                    contract_number="CTR-2026-STRAT-DISP",
                    buyer_org_id=buyer_id,
                    seller_org_id=str(seller_org_1),
                    supplier_profile_id=str(supp1.id),
                    component_id=str(comp1.id),
                    title=f"Master Supply Agreement - {supp1.name}",
                    contracted_unit_price=820.0,
                    volume_commitment=800000.0,
                    fulfilled_volume=84000.0,
                    start_date=datetime.now(timezone.utc) - timedelta(days=60),
                    end_date=datetime.now(timezone.utc) + timedelta(days=305),
                    renewal_date=datetime.now(timezone.utc) + timedelta(days=275),
                    discount_percent=3.0,
                    payment_terms="Net 30",
                    delivery_terms="FOB Origin",
                    status="active",
                    notes="Strategic Tier-1 contract covering baseline requirements in INR.",
                )

                ctr2 = EnterpriseContract(
                    contract_number="CTR-2026-RENEW-MEM",
                    buyer_org_id=buyer_id,
                    seller_org_id=str(seller_org_2),
                    supplier_profile_id=str(supp2.id),
                    component_id=str(comp2.id),
                    title=f"Blanket Purchase Agreement - {supp2.name}",
                    contracted_unit_price=450.0,
                    volume_commitment=1200000.0,
                    fulfilled_volume=150000.0,
                    start_date=datetime.now(timezone.utc) - timedelta(days=340),
                    end_date=datetime.now(timezone.utc) + timedelta(days=20),  # Expiring in 20 days -> triggers 'expiring_soon'
                    renewal_date=datetime.now(timezone.utc) + timedelta(days=10),
                    discount_percent=2.5,
                    payment_terms="Net 45",
                    delivery_terms="FOB Origin",
                    status="expiring_soon",
                    notes="Expiring soon blanket agreement under active renewal review.",
                )

                db.add_all([ctr1, ctr2])
                db.commit()
                print("Seeded 2 enterprise supply contracts.")

        # 3. Seed Shipments if not present and POs exist
        pos = db.query(EnterprisePurchaseOrder).filter(EnterprisePurchaseOrder.buyer_org_id == buyer_id).all()
        if pos:
            shipment_count = db.query(Shipment).count()
            if shipment_count < 2:
                print(f"Existing shipments count: {shipment_count}. Seeding shipments for POs...")
                po1 = pos[0]
                po2 = pos[1] if len(pos) > 1 else pos[0]

                sh1 = Shipment(
                    purchase_order_id=str(po1.id),
                    tracking_number="BD-EXP-89214710",
                    carrier_name="BlueDart Aviation Express",
                    shipping_method="Air Cargo",
                    origin_location="Suwon Semiconductor Hub, South Korea",
                    destination_location="Bengaluru Mobile Manufacturing Facility, India",
                    quantity_shipped=po1.quantity if po1.quantity else 25000.0,
                    transit_days=3,
                    delay_days=0,
                    shipped_at=datetime.now(timezone.utc) - timedelta(days=1),
                    estimated_delivery_at=datetime.now(timezone.utc) + timedelta(days=2),
                    status="in_transit",
                    tracking_events_json=[
                        {"timestamp": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(), "location": "Incheon Air Cargo Terminal", "event": "Departed international facility"},
                        {"timestamp": datetime.now(timezone.utc).isoformat(), "location": "Bengaluru International Airport", "event": "Cleared customs & dispatched to local hub"},
                    ],
                )
                sh2 = Shipment(
                    purchase_order_id=str(po2.id),
                    tracking_number="DELHIVERY-AIR-441209",
                    carrier_name="Delhivery Freight Express",
                    shipping_method="Air Cargo",
                    origin_location="Chennai Port Logistics Hub, India",
                    destination_location="Bengaluru Mobile Manufacturing Facility, India",
                    quantity_shipped=po2.quantity if po2.quantity else 15000.0,
                    transit_days=2,
                    delay_days=1,
                    shipped_at=datetime.now(timezone.utc) - timedelta(days=3),
                    estimated_delivery_at=datetime.now(timezone.utc) - timedelta(days=1),
                    actual_delivery_at=datetime.now(timezone.utc) - timedelta(hours=6),
                    status="delivered",
                    tracking_events_json=[
                        {"timestamp": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(), "location": "Chennai Freight Station", "event": "Cargo manifested"},
                        {"timestamp": (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat(), "location": "Bengaluru Plant Gate 3", "event": "Delivered and verified against PO"},
                    ],
                )
                db.add_all([sh1, sh2])
                db.commit()
                print("Seeded 2 PO shipments.")

        print("Phase 5 readiness seeding complete.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_contracts_and_readiness()
