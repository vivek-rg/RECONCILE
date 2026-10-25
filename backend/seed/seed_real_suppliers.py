"""Loader for manually provided real/pilot suppliers with data_provenance='real_pilot'.

Accepts a JSON or CSV file of consented pilot suppliers and integrates them into the database.
"""

import sys
import json
import os
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any

from app.db.session import SessionLocal
from app.models.supplier import Supplier, SupplierProduct, Contract
from app.models.product import Product
from app.models.audit_log import AuditLog


def load_real_suppliers(file_path: str = "seed/real_suppliers_template.json") -> int:
    """Load real pilot suppliers from a JSON file into the database."""
    if not os.path.exists(file_path):
        alt_path = os.path.join(os.path.dirname(__file__), os.path.basename(file_path))
        if os.path.exists(alt_path):
            file_path = alt_path
        else:
            print(f"Template or input file not found at: {file_path}")
            return 0

    with open(file_path, "r", encoding="utf-8") as f:
        suppliers_data = json.load(f)

    db = SessionLocal()
    inserted_count = 0
    try:
        now = datetime.now(timezone.utc)
        for s_data in suppliers_data:
            # Check if supplier already exists by name
            existing = db.query(Supplier).filter(
                Supplier.name == s_data["name"],
                Supplier.data_provenance == "real_pilot"
            ).first()

            if existing:
                supp = existing
                supp.location = s_data["location"]
                supp.lat = s_data["lat"]
                supp.lng = s_data["lng"]
                supp.capacity = s_data.get("capacity", 100000.0)
                supp.status = s_data.get("status", "active")
                supp.reliability_score = s_data.get("reliability_score", 0.95)
            else:
                supp = Supplier(
                    name=s_data["name"],
                    category=s_data.get("category", "Packaging Materials"),
                    location=s_data["location"],
                    lat=s_data["lat"],
                    lng=s_data["lng"],
                    capacity=s_data.get("capacity", 100000.0),
                    status=s_data.get("status", "active"),
                    reliability_score=s_data.get("reliability_score", 0.95),
                    data_provenance="real_pilot"
                )
                db.add(supp)
                db.flush()
                inserted_count += 1

            # Process products
            if "products" in s_data:
                for prod_item in s_data["products"]:
                    # Find matching product by name
                    product = db.query(Product).filter(
                        Product.name == prod_item["product_name"]
                    ).first()

                    if not product:
                        product = Product(
                            name=prod_item["product_name"],
                            category=s_data.get("category", "Packaging Materials"),
                            unit_of_measure=prod_item.get("uom", "units")
                        )
                        db.add(product)
                        db.flush()

                    # Upsert SupplierProduct
                    sp = db.query(SupplierProduct).filter(
                        SupplierProduct.supplier_id == supp.id,
                        SupplierProduct.product_id == product.id
                    ).first()

                    if not sp:
                        sp = SupplierProduct(
                            supplier_id=supp.id,
                            product_id=product.id,
                            price=prod_item["price"],
                            lead_time_days=prod_item["lead_time_days"],
                            capacity=prod_item.get("capacity", 50000.0),
                            min_order_qty=prod_item.get("min_order_qty", 50.0),
                            data_provenance="real_pilot"
                        )
                        db.add(sp)
                    else:
                        sp.price = prod_item["price"]
                        sp.lead_time_days = prod_item["lead_time_days"]

            # Process contracts
            if "contracts" in s_data:
                c_data = s_data["contracts"]
                contract = db.query(Contract).filter(
                    Contract.supplier_id == supp.id
                ).first()
                if not contract:
                    contract = Contract(
                        supplier_id=supp.id,
                        min_order_qty=c_data.get("min_order_qty", 50.0),
                        max_order_qty=c_data.get("max_order_qty", 50000.0),
                        exclusivity_terms=c_data.get("exclusivity_terms"),
                        valid_until=now + timedelta(days=365),
                        data_provenance="real_pilot"
                    )
                    db.add(contract)

        db.commit()

        # Log audit record
        audit = AuditLog(
            actor="SEED_REAL_PILOT",
            description=f"Loaded {len(suppliers_data)} real pilot suppliers with data_provenance='real_pilot'.",
            timestamp=now
        )
        db.add(audit)
        db.commit()

        print(f"[OK] Successfully loaded {len(suppliers_data)} pilot suppliers with data_provenance='real_pilot'.")
        return len(suppliers_data)

    except Exception as e:
        db.rollback()
        print(f"[ERROR] Error loading real pilot suppliers: {e}")
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    file_path = sys.argv[1] if len(sys.argv) > 1 else "seed/real_suppliers_template.json"
    load_real_suppliers(file_path)
