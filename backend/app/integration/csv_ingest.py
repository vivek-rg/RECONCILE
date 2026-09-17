"""CSV and Excel data ingestion and schema normalization service.

Normalizes supplier catalogue files into the primary database tables.
"""

import io
import csv
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
import pandas as pd
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.supplier import Supplier, SupplierProduct
from app.models.product import Product
from app.models.audit_log import AuditLog


def ingest_suppliers_csv(
    file_bytes: bytes,
    filename: str,
    default_provenance: str = "real_directory",
    db: Optional[Session] = None
) -> Dict[str, Any]:
    """Parse and normalize CSV or Excel file containing supplier catalogue data."""
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True

    try:
        # Read with pandas
        if filename.endswith(".xlsx") or filename.endswith(".xls"):
            df = pd.read_excel(io.BytesIO(file_bytes))
        else:
            df = pd.read_csv(io.BytesIO(file_bytes))

        # Standardize column headers
        df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

        suppliers_created = 0
        products_created = 0
        catalog_links_created = 0
        now = datetime.now(timezone.utc)

        for _, row in df.iterrows():
            supp_name = str(row.get("supplier_name", row.get("name", ""))).strip()
            if not supp_name:
                continue

            category = str(row.get("category", "Packaging Materials")).strip()
            location = str(row.get("location", "Unknown Location")).strip()
            lat = float(row.get("lat", row.get("latitude", 30.0)))
            lng = float(row.get("lng", row.get("longitude", -95.0)))
            capacity = float(row.get("capacity", 100000.0))
            rel = float(row.get("reliability_score", row.get("reliability", 0.95)))
            provenance = str(row.get("data_provenance", default_provenance)).strip()

            # Find or create supplier
            supplier = db.query(Supplier).filter(Supplier.name == supp_name).first()
            if not supplier:
                supplier = Supplier(
                    name=supp_name,
                    category=category,
                    location=location,
                    lat=lat,
                    lng=lng,
                    capacity=capacity,
                    status="active",
                    reliability_score=rel,
                    data_provenance=provenance
                )
                db.add(supplier)
                db.flush()
                suppliers_created += 1

            # Product details if provided in row
            prod_name = str(row.get("product_name", row.get("item_name", ""))).strip()
            if prod_name:
                product = db.query(Product).filter(Product.name == prod_name).first()
                if not product:
                    product = Product(
                        name=prod_name,
                        category=category,
                        unit_of_measure=str(row.get("uom", "units"))
                    )
                    db.add(product)
                    db.flush()
                    products_created += 1

                # SupplierProduct link
                price = float(row.get("price", row.get("unit_price", 20.0)))
                lead_time = int(row.get("lead_time_days", row.get("lead_time", 7)))
                sp_capacity = float(row.get("product_capacity", capacity * 0.3))
                moq = float(row.get("min_order_qty", row.get("moq", 50.0)))

                sp = db.query(SupplierProduct).filter(
                    SupplierProduct.supplier_id == supplier.id,
                    SupplierProduct.product_id == product.id
                ).first()

                if not sp:
                    sp = SupplierProduct(
                        supplier_id=supplier.id,
                        product_id=product.id,
                        price=price,
                        lead_time_days=lead_time,
                        capacity=sp_capacity,
                        min_order_qty=moq,
                        data_provenance=provenance
                    )
                    db.add(sp)
                    catalog_links_created += 1
                else:
                    sp.price = price
                    sp.lead_time_days = lead_time

        db.commit()

        # Log audit entry
        audit = AuditLog(
            actor="CSV_INGEST",
            description=f"Ingested file '{filename}': {suppliers_created} suppliers, {products_created} products, {catalog_links_created} catalog entries.",
            timestamp=now
        )
        db.add(audit)
        db.commit()

        return {
            "status": "success",
            "suppliers_created": suppliers_created,
            "products_created": products_created,
            "catalog_links_created": catalog_links_created,
            "filename": filename
        }
    finally:
        if close_db:
            db.close()
