"""Reproducible, idempotent seeder for packaging materials category with synthetic data.

Provenance: 'synthetic'
Target category: Packaging Materials
Suppliers: 35 realistic suppliers across regional clusters (Texas/Gulf Coast, Midwest, West Coast, Southeast)
"""

import sys
import random
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any

from app.db.base import Base
from app.db.session import SessionLocal, sync_engine
from app.models.supplier import Supplier, SupplierProduct, Contract
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.inventory import Inventory
from app.models.disruption_event import DisruptionEvent, AffectedOrder
from app.models.audit_log import AuditLog

# Seed random generator for determinism
random.seed(42)

PACKAGING_PRODUCTS = [
    {"name": "Heavy-Duty Corrugated Shipping Boxes (24x18x18)", "category": "Packaging Materials", "uom": "boxes"},
    {"name": "Biodegradable Bubble Wrap Rolls (500ft)", "category": "Packaging Materials", "uom": "rolls"},
    {"name": "Industrial High-Tensile Stretch Film (80 Gauge)", "category": "Packaging Materials", "uom": "rolls"},
    {"name": "Reinforced Kraft Packing Tape (3-inch)", "category": "Packaging Materials", "uom": "cases"},
    {"name": "Moisture-Barrier Antistatic Bags (12x16)", "category": "Packaging Materials", "uom": "packs"},
    {"name": "Custom Die-Cut Foam Edge Protectors", "category": "Packaging Materials", "uom": "cartons"},
    {"name": "Molded Pulp Cushioning Inserts", "category": "Packaging Materials", "uom": "cartons"},
    {"name": "Thermoformed Recycled PET Clamshells", "category": "Packaging Materials", "uom": "units"},
    {"name": "Polypropylene Strapping Banding Coil", "category": "Packaging Materials", "uom": "coils"},
    {"name": "Heavy-Duty Heat Shrink Poly Tubing", "category": "Packaging Materials", "uom": "rolls"},
]

# 35 realistic suppliers with locations, lat/lng coordinates, capacities, baseline reliability
SUPPLIER_PROFILES = [
    # Gulf Coast / Houston Cluster (Subject to severe weather scenario)
    {"name": "Gulf Coast Corrugated Packaging Co.", "location": "Houston, TX", "lat": 29.7604, "lng": -95.3698, "capacity": 150000, "rel": 0.94},
    {"name": "Bayou City Polymer & Wrap Ltd.", "location": "Pasadena, TX", "lat": 29.6911, "lng": -95.2091, "capacity": 120000, "rel": 0.92},
    {"name": "Lone Star Industrial Containers", "location": "Galveston, TX", "lat": 29.3013, "lng": -94.7977, "capacity": 85000, "rel": 0.91},
    {"name": "Port City Fiber & Kraft Works", "location": "Beaumont, TX", "lat": 30.0802, "lng": -94.1266, "capacity": 95000, "rel": 0.93},
    {"name": "Trinity River Packaging Solutions", "location": "Liberty, TX", "lat": 30.0580, "lng": -94.7958, "capacity": 70000, "rel": 0.90},
    {"name": "Texas Coastal Protective Wrap", "location": "Texas City, TX", "lat": 29.3838, "lng": -94.9027, "capacity": 110000, "rel": 0.95},
    {"name": "San Jacinto Box & Pallet Inc.", "location": "Baytown, TX", "lat": 29.7355, "lng": -94.9774, "capacity": 130000, "rel": 0.93},

    # Midwest Cluster (Reliable inland backup suppliers)
    {"name": "Midwest Pulp & Box Corporation", "location": "Chicago, IL", "lat": 41.8781, "lng": -87.6298, "capacity": 200000, "rel": 0.98},
    {"name": "Great Lakes Eco-Packaging Corp", "location": "Milwaukee, WI", "lat": 43.0389, "lng": -87.9065, "capacity": 140000, "rel": 0.97},
    {"name": "Heartland Poly & Tape Systems", "location": "Indianapolis, IN", "lat": 39.7684, "lng": -86.1581, "capacity": 160000, "rel": 0.96},
    {"name": "Buckeye Corrugated Innovations", "location": "Columbus, OH", "lat": 39.9612, "lng": -82.9988, "capacity": 175000, "rel": 0.97},
    {"name": "Prairie State Cushioning Co.", "location": "Peoria, IL", "lat": 40.6936, "lng": -89.5890, "capacity": 90000, "rel": 0.95},
    {"name": "Wolverine Container & Film", "location": "Grand Rapids, MI", "lat": 42.9634, "lng": -85.6681, "capacity": 125000, "rel": 0.96},
    {"name": "Ozark Industrial Packaging LLC", "location": "St. Louis, MO", "lat": 38.6270, "lng": -90.1994, "capacity": 115000, "rel": 0.94},

    # Southeast Cluster (Regional backups)
    {"name": "Peach State Kraft & Board Corp", "location": "Atlanta, GA", "lat": 33.7490, "lng": -84.3880, "capacity": 180000, "rel": 0.96},
    {"name": "Carolina EcoWrap & Strapping", "location": "Charlotte, NC", "lat": 35.2271, "lng": -80.8431, "capacity": 145000, "rel": 0.95},
    {"name": "Volunteer Packaging Fabricators", "location": "Nashville, TN", "lat": 36.1627, "lng": -86.7816, "capacity": 130000, "rel": 0.97},
    {"name": "Appalachian Box & Board Works", "location": "Knoxville, TN", "lat": 35.9606, "lng": -83.9207, "capacity": 80000, "rel": 0.93},
    {"name": "Bluegrass Thermoforming Corp", "location": "Louisville, KY", "lat": 38.2527, "lng": -85.7585, "capacity": 105000, "rel": 0.96},
    {"name": "Piedmont Protective Packaging", "location": "Greensboro, NC", "lat": 36.0726, "lng": -79.7920, "capacity": 95000, "rel": 0.94},
    {"name": "Magnolia State Container Works", "location": "Jackson, MS", "lat": 32.2988, "lng": -90.1848, "capacity": 85000, "rel": 0.92},

    # West & Southwest Cluster
    {"name": "Pacific Northwest Pulp & Paper", "location": "Portland, OR", "lat": 45.5152, "lng": -122.6784, "capacity": 160000, "rel": 0.98},
    {"name": "Cascadia Protective Materials", "location": "Seattle, WA", "lat": 47.6062, "lng": -122.3321, "capacity": 140000, "rel": 0.97},
    {"name": "Silicon Valley CleanPack Corp", "location": "San Jose, CA", "lat": 37.3382, "lng": -121.8863, "capacity": 90000, "rel": 0.99},
    {"name": "Golden State Corrugated Mills", "location": "Sacramento, CA", "lat": 38.5816, "lng": -121.4944, "capacity": 150000, "rel": 0.95},
    {"name": "Desert Sun Polyethylene & Films", "location": "Phoenix, AZ", "lat": 33.4484, "lng": -112.0740, "capacity": 135000, "rel": 0.96},
    {"name": "Rio Grande Box & Cushioning", "location": "Albuquerque, NM", "lat": 35.0844, "lng": -106.6504, "capacity": 75000, "rel": 0.93},
    {"name": "Rocky Mountain EcoContainers", "location": "Denver, CO", "lat": 39.7392, "lng": -104.9903, "capacity": 110000, "rel": 0.97},

    # Northeast / Mid-Atlantic Cluster
    {"name": "Empire State Corrugated Packaging", "location": "Albany, NY", "lat": 42.6526, "lng": -73.7562, "capacity": 170000, "rel": 0.97},
    {"name": "Keystone Industrial Wrapping", "location": "Allentown, PA", "lat": 40.6023, "lng": -75.4714, "capacity": 155000, "rel": 0.96},
    {"name": "New England Fiber & Board Co.", "location": "Hartford, CT", "lat": 41.7658, "lng": -72.6734, "capacity": 100000, "rel": 0.98},
    {"name": "Allegheny Protective Products", "location": "Pittsburgh, PA", "lat": 40.4406, "lng": -79.9959, "capacity": 120000, "rel": 0.95},
    {"name": "Delaware Valley Container Corp", "location": "Wilmington, DE", "lat": 39.7447, "lng": -75.5484, "capacity": 90000, "rel": 0.94},
    {"name": "Chesapeake Strapping & Tape Ltd", "location": "Baltimore, MD", "lat": 39.2904, "lng": -76.6122, "capacity": 115000, "rel": 0.95},
    {"name": "Pine Tree State Kraft Mills", "location": "Bangor, ME", "lat": 44.8016, "lng": -68.7712, "capacity": 85000, "rel": 0.96},
]


def seed_synthetic_data():
    """Idempotently seed the packaging materials category."""
    db = SessionLocal()
    try:
        # 1. Clean existing synthetic packaging data to guarantee idempotency
        print("Ensuring clean synthetic data baseline...")
        Base.metadata.create_all(bind=sync_engine)
        db.query(AuditLog).filter(AuditLog.actor == "SEED_SYNTHETIC").delete()
        db.query(AffectedOrder).delete()
        db.query(DisruptionEvent).filter(DisruptionEvent.status == "simulated").delete()
        db.query(PurchaseOrderItem).delete()
        db.query(PurchaseOrder).filter(PurchaseOrder.data_provenance == "synthetic").delete()
        db.query(Inventory).filter(Inventory.data_provenance == "synthetic").delete()
        db.query(Contract).filter(Contract.data_provenance == "synthetic").delete()
        db.query(SupplierProduct).filter(SupplierProduct.data_provenance == "synthetic").delete()
        db.query(Product).filter(Product.category == "Packaging Materials").delete()
        db.query(Supplier).filter(Supplier.data_provenance == "synthetic").delete()
        db.commit()

        # 2. Seed Products
        print("Seeding normalized master products...")
        product_entities = []
        for p_data in PACKAGING_PRODUCTS:
            prod = Product(
                name=p_data["name"],
                category=p_data["category"],
                unit_of_measure=p_data["uom"]
            )
            db.add(prod)
            product_entities.append(prod)
        db.commit()

        # 3. Seed Suppliers
        print("Seeding 35 realistic packaging suppliers with provenance='synthetic'...")
        supplier_entities = []
        for s_data in SUPPLIER_PROFILES:
            supp = Supplier(
                name=s_data["name"],
                category="Packaging Materials",
                location=s_data["location"],
                lat=s_data["lat"],
                lng=s_data["lng"],
                capacity=s_data["capacity"],
                status="active",
                reliability_score=s_data["rel"],
                data_provenance="synthetic"
            )
            db.add(supp)
            supplier_entities.append(supp)
        db.commit()

        # 4. Seed Supplier Products & Pricing / Lead-time matrix
        print("Generating supplier-product pricing, capacity and lead times...")
        base_prices = [18.50, 42.00, 34.00, 28.00, 15.00, 22.50, 19.80, 0.85, 45.00, 62.00]
        supp_sp_map: Dict[str, List[SupplierProduct]] = {}

        for supp in supplier_entities:
            supp_sp_map[supp.id] = []
            # Each supplier produces 4 to 8 packaging SKUs
            assigned_prods = random.sample(product_entities, k=random.randint(5, 9))
            for prod in assigned_prods:
                p_idx = product_entities.index(prod)
                price_variance = random.uniform(0.88, 1.15)
                unit_price = round(base_prices[p_idx] * price_variance, 2)
                lead_time = random.randint(3, 14)
                supp_capacity = round(supp.capacity * random.uniform(0.15, 0.35))
                min_order = random.choice([50.0, 100.0, 250.0, 500.0])

                sp = SupplierProduct(
                    supplier_id=supp.id,
                    product_id=prod.id,
                    price=unit_price,
                    lead_time_days=lead_time,
                    capacity=supp_capacity,
                    min_order_qty=min_order,
                    data_provenance="synthetic"
                )
                db.add(sp)
                supp_sp_map[supp.id].append(sp)

            # Seed Contract
            contract = Contract(
                supplier_id=supp.id,
                min_order_qty=100.0,
                max_order_qty=round(supp.capacity * 0.75),
                exclusivity_terms=None if random.random() > 0.15 else "First right of refusal within Texas corridor",
                valid_until=datetime.now(timezone.utc) + timedelta(days=365),
                data_provenance="synthetic"
            )
            db.add(contract)

        db.commit()

        # 5. Seed Inventory Levels and Safety Stock
        print("Seeding warehouse inventory and safety stocks...")
        for prod in product_entities:
            inv = Inventory(
                product_id=prod.id,
                warehouse_id="WH-CENTRAL-TEXAS",
                quantity=random.uniform(5000, 25000),
                safety_stock=random.uniform(3000, 8000),
                data_provenance="synthetic"
            )
            db.add(inv)
        db.commit()

        # 6. Seed Historical & Open Purchase Orders for Demonstration
        print("Seeding historical and active purchase orders...")
        now = datetime.now(timezone.utc)
        
        # Primary Houston supplier for the flagship storm scenario
        primary_houston = supplier_entities[0] # Gulf Coast Corrugated Packaging Co.
        houston_sp_map = {sp.product_id: sp for sp in supp_sp_map.get(primary_houston.id, [])}
        
        # Create active POs on the Houston supplier
        for days_ago in [5, 12, 18]:
            po_date = now - timedelta(days=days_ago)
            po = PurchaseOrder(
                supplier_id=primary_houston.id,
                date=po_date,
                status="in_transit" if days_ago == 5 else "placed",
                total_value=0.0,
                data_provenance="synthetic"
            )
            db.add(po)

            po_total = 0.0
            for prod in product_entities[:3]:
                sp = houston_sp_map.get(prod.id)
                item_price = round(sp.price * random.uniform(0.98, 1.02), 2) if sp else 18.50
                qty = random.choice([1500.0, 2500.0, 4000.0])
                po_total += qty * item_price
                poi = PurchaseOrderItem(
                    po_id=po.id,
                    product_id=prod.id,
                    quantity=qty,
                    price=item_price
                )
                db.add(poi)
            po.total_value = round(po_total, 2)

        # Create historical delivered POs across Midwest and Southeast suppliers
        for supp in supplier_entities[1:]:
            supp_sps = supp_sp_map.get(supp.id, [])
            for i in range(random.randint(2, 4)):
                po_date = now - timedelta(days=random.randint(25, 180))
                po = PurchaseOrder(
                    supplier_id=supp.id,
                    date=po_date,
                    status="delivered",
                    total_value=0.0,
                    data_provenance="synthetic"
                )
                db.add(po)

                po_total = 0.0
                target_sp = random.choice(supp_sps) if supp_sps else None
                target_prod_id = target_sp.product_id if target_sp else product_entities[0].id
                poi_price = round(target_sp.price * random.uniform(0.98, 1.02), 2) if target_sp else 20.00
                poi_qty = random.choice([1000.0, 2000.0, 3000.0])
                po_total = poi_qty * poi_price
                poi = PurchaseOrderItem(
                    po_id=po.id,
                    product_id=target_prod_id,
                    quantity=poi_qty,
                    price=poi_price
                )
                db.add(poi)
                po.total_value = round(po_total, 2)

        db.commit()

        # Log audit entry
        audit = AuditLog(
            actor="SEED_SYNTHETIC",
            description=f"Seeded 35 synthetic packaging suppliers, {len(product_entities)} master SKUs, and historical PO baseline.",
            timestamp=now
        )
        db.add(audit)
        db.commit()

        print(f"[OK] Successfully seeded 35 synthetic suppliers and {len(product_entities)} SKUs in 'Packaging Materials'.")

    except Exception as e:
        db.rollback()
        print(f"[ERROR] Error during synthetic seeding: {e}")
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    seed_synthetic_data()
