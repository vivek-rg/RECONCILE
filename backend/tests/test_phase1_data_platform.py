"""Automated test suite for Phase 1: Core Data Platform and Data Provenance."""

import pytest
from app.db.session import SessionLocal
from app.models.supplier import Supplier, SupplierProduct, Contract
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.inventory import Inventory
from app.models.disruption_event import DisruptionEvent
from app.models.audit_log import AuditLog
from seed.seed_synthetic import seed_synthetic_data
from seed.seed_real_suppliers import load_real_suppliers


def test_seed_synthetic_idempotency_and_provenance():
    """Verify seed_synthetic runs twice without error and assigns data_provenance='synthetic'."""
    seed_synthetic_data()
    seed_synthetic_data()

    db = SessionLocal()
    try:
        synthetic_suppliers = db.query(Supplier).filter(Supplier.data_provenance == "synthetic").all()
        assert len(synthetic_suppliers) >= 35, f"Expected >= 35 synthetic suppliers, found {len(synthetic_suppliers)}"

        for supp in synthetic_suppliers:
            assert supp.category == "Packaging Materials"
            assert supp.data_provenance == "synthetic"
            assert supp.id is not None
            assert len(supp.id) == 36  # UUID length

        synthetic_products = db.query(Product).filter(Product.category == "Packaging Materials").all()
        assert len(synthetic_products) >= 10

        synthetic_pos = db.query(PurchaseOrder).filter(PurchaseOrder.data_provenance == "synthetic").all()
        assert len(synthetic_pos) > 0
    finally:
        db.close()


def test_seed_real_suppliers_and_provenance():
    """Verify seed_real_suppliers loads pilot suppliers tagged with data_provenance='real_pilot'."""
    load_real_suppliers("seed/real_suppliers_template.json")

    db = SessionLocal()
    try:
        pilot_suppliers = db.query(Supplier).filter(Supplier.data_provenance == "real_pilot").all()
        assert len(pilot_suppliers) >= 2, "Pilot suppliers should be loaded"

        for supp in pilot_suppliers:
            assert supp.data_provenance == "real_pilot"
            assert "Pilot Partner" in supp.name

        # Verify supplier products with real_pilot provenance
        pilot_sp = db.query(SupplierProduct).filter(SupplierProduct.data_provenance == "real_pilot").all()
        assert len(pilot_sp) >= 4
    finally:
        db.close()


def test_join_suppliers_products_and_provenances():
    """Verify join query joining suppliers -> supplier_products -> products for both provenance types."""
    db = SessionLocal()
    try:
        # 1. Join for synthetic
        synthetic_join = (
            db.query(Supplier.name, Product.name, SupplierProduct.price, Supplier.data_provenance)
            .join(SupplierProduct, Supplier.id == SupplierProduct.supplier_id)
            .join(Product, Product.id == SupplierProduct.product_id)
            .filter(Supplier.data_provenance == "synthetic")
            .all()
        )
        assert len(synthetic_join) > 50
        for s_name, p_name, price, prov in synthetic_join[:5]:
            assert prov == "synthetic"
            assert price > 0

        # 2. Join for real_pilot
        pilot_join = (
            db.query(Supplier.name, Product.name, SupplierProduct.price, Supplier.data_provenance)
            .join(SupplierProduct, Supplier.id == SupplierProduct.supplier_id)
            .join(Product, Product.id == SupplierProduct.product_id)
            .filter(Supplier.data_provenance == "real_pilot")
            .all()
        )
        assert len(pilot_join) >= 4
        for s_name, p_name, price, prov in pilot_join:
            assert prov == "real_pilot"
            assert price > 0
    finally:
        db.close()


def test_audit_log_entries():
    """Verify that seed operations wrote entries to the immutable audit log."""
    db = SessionLocal()
    try:
        logs = db.query(AuditLog).all()
        assert len(logs) >= 2
        actors = [l.actor for l in logs]
        assert "SEED_SYNTHETIC" in actors
        assert "SEED_REAL_PILOT" in actors
    finally:
        db.close()
