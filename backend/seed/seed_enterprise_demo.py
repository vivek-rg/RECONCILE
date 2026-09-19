"""Deterministic Seed Script for RECONCILE Enterprise Mobile-Hardware Manufacturing.

Seeds:
1. Organizations:
   - Apex Mobile Technologies (Buyer Organization)
   - Micronix Semiconductor (Seller 1 - RAM)
   - Lumina Optronics (Seller 2 - OLED Displays)
   - OptiCore Sensor Labs (Seller 3 - Cameras)
   - Voltix Energy Systems (Battery Supplier)
   - Krypton Silicon Fab (Processor Supplier)

2. Demo Users (Password: '123'):
   - buyer@gmail.com -> Mobile Manufacturer Procurement Director
   - seller1@gmail.com -> Micronix Key Account Executive
   - seller2@gmail.com -> Lumina Optronics Commercial Director
   - seller3@gmail.com -> OptiCore Sensor Labs Sales VP

3. Components (Mobile Hardware BOM):
   - 6.7" 120Hz AMOLED Display (Target: ₹820)
   - LPDDR5X 16GB RAM Module (Target: ₹450)
   - 50MP OIS Triple Camera Sensor (Target: ₹620)
   - 5000mAh High-Density Li-Polymer Battery (Target: ₹280)
   - 4nm Octa-Core 5G Processor (Target: ₹1,450)

4. Suppliers & Catalog:
   - 3+ qualified suppliers per major component with realistic pricing, capacities, and lead times.
   - For Display:
     * Lumina Optronics: Priority 1, ₹820/unit, 7d lead time, 96% reliability
     * VisionTech OLED: Priority 2, ₹805/unit, 9d lead time, 94% reliability
     * ApexScreen Display: Priority 3, ₹850/unit, 6d lead time, 97% reliability

5. Initial Sourcing Strategies & RFQ History
"""

import sys
import uuid
import time
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, sync_engine
from app.models.enterprise import (
    Organization,
    EnterpriseUser,
    Component,
    SupplierProfile,
    SupplierCatalogItem,
    SupplierPriority,
    RFQ,
    RFQRecipient,
    Quotation,
    QuotationVersion,
    Negotiation,
    NegotiationMessage,
    EnterprisePurchaseOrder,
    ApprovalPolicy,
    ApprovalRequest,
    AuditEvent,
    Notification,
    PriorityWeights,
    EnterpriseContract,
    Shipment,
    SupplierPerformanceRecord,
    SupplierOnboardingRequest,
    EnterpriseDocument,
    DecisionLedger,
    PolicyDefinition,
    FinancialReconciliationRecord,
    ProductionLine,
    CustomerOrder,
    DomainEvent,
    AgentRun,
)
from app.models.recommendation import Recommendation
from app.models.action import Action
from app.models.disruption_event import DisruptionEvent, AffectedOrder

from app.auth.security import hash_password

DEMO_PASSWORD_HASH = hash_password("123")


def seed_enterprise_data(db: Session) -> None:
    """Populate enterprise mobile manufacturing dataset deterministically."""
    print("Seeding RECONCILE Enterprise Organizations & Multi-Tenant Data...")

    # 1. Clean existing enterprise records if needed
    db.query(AgentRun).delete()
    db.query(DomainEvent).delete()
    db.query(Action).delete()
    db.query(Recommendation).delete()
    db.query(AffectedOrder).delete()
    db.query(DisruptionEvent).delete()
    db.query(FinancialReconciliationRecord).delete()
    db.query(DecisionLedger).delete()
    db.query(CustomerOrder).delete()
    db.query(ProductionLine).delete()
    db.query(Shipment).delete()
    db.query(EnterpriseDocument).delete()
    db.query(EnterpriseContract).delete()
    db.query(SupplierPerformanceRecord).delete()
    db.query(SupplierOnboardingRequest).delete()
    db.query(PriorityWeights).delete()
    db.query(QuotationVersion).delete()
    db.query(Notification).delete()
    db.query(AuditEvent).delete()
    db.query(ApprovalRequest).delete()
    db.query(ApprovalPolicy).delete()
    db.query(EnterprisePurchaseOrder).delete()
    db.query(NegotiationMessage).delete()
    db.query(Negotiation).delete()
    db.query(Quotation).delete()
    db.query(RFQRecipient).delete()
    db.query(RFQ).delete()
    db.query(SupplierPriority).delete()
    db.query(SupplierCatalogItem).delete()
    db.query(SupplierProfile).delete()
    db.query(Component).delete()
    db.query(EnterpriseUser).delete()
    db.query(Organization).delete()
    db.commit()

    # 2. Create Organizations
    buyer_org = Organization(
        id=str(uuid.uuid4()),
        name="Apex Mobile Technologies Inc.",
        type="buyer",
        industry="Consumer Electronics & Smartphone Hardware",
        slug="apex-mobile",
        settings_json={"currency": "INR", "tier": "Enterprise Flagship OEM"},
    )
    seller_ram = Organization(
        id=str(uuid.uuid4()),
        name="Micronix Semiconductor Ltd.",
        type="seller",
        industry="DRAM & High-Speed Memory",
        slug="micronix-ram",
        settings_json={"primary_component": "RAM"},
    )
    seller_display = Organization(
        id=str(uuid.uuid4()),
        name="Lumina Optronics Co.",
        type="seller",
        industry="OLED & MicroLED Displays",
        slug="lumina-displays",
        settings_json={"primary_component": "Display"},
    )
    seller_camera = Organization(
        id=str(uuid.uuid4()),
        name="OptiCore Sensor Labs",
        type="seller",
        industry="Optical Imaging & CMOS Sensors",
        slug="opticore-cameras",
        settings_json={"primary_component": "Camera"},
    )
    seller_battery = Organization(
        id=str(uuid.uuid4()),
        name="Voltix Energy Systems",
        type="seller",
        industry="Lithium-Polymer Cells",
        slug="voltix-batteries",
        settings_json={"primary_component": "Battery"},
    )
    seller_processor = Organization(
        id=str(uuid.uuid4()),
        name="Krypton Silicon Fab",
        type="seller",
        industry="Semiconductor Wafer Fabrication",
        slug="krypton-fab",
        settings_json={"primary_component": "Processor"},
    )
    seller_visiontech = Organization(
        id=str(uuid.uuid4()),
        name="VisionTech OLED Solutions",
        type="seller",
        industry="Next-Gen AMOLED Displays",
        slug="visiontech-oled",
        settings_json={"primary_component": "Display"},
    )
    seller_apexscreen = Organization(
        id=str(uuid.uuid4()),
        name="ApexScreen Display Works",
        type="seller",
        industry="Commercial Display Modules",
        slug="apexscreen-displays",
        settings_json={"primary_component": "Display"},
    )

    db.add_all([buyer_org, seller_ram, seller_display, seller_camera, seller_battery, seller_processor, seller_visiontech, seller_apexscreen])
    db.commit()

    # 3. Create Demo Users
    users = [
        EnterpriseUser(
            id=str(uuid.uuid4()),
            organization_id=buyer_org.id,
            email="buyer@gmail.com",
            hashed_password=DEMO_PASSWORD_HASH,
            full_name="Sarah Chen (Procurement Director)",
            role="procurement_manager",
            department="Global Sourcing & Supply Chain",
        ),
        EnterpriseUser(
            id=str(uuid.uuid4()),
            organization_id=seller_ram.id,
            email="seller1@gmail.com",
            hashed_password=DEMO_PASSWORD_HASH,
            full_name="Alex Vance (Memory Sales Director)",
            role="seller_rep",
            department="B2B Commercial Accounts",
        ),
        EnterpriseUser(
            id=str(uuid.uuid4()),
            organization_id=seller_display.id,
            email="seller2@gmail.com",
            hashed_password=DEMO_PASSWORD_HASH,
            full_name="Marcus Thorne (Display Operations VP)",
            role="seller_rep",
            department="Global Panel Distribution",
        ),
        EnterpriseUser(
            id=str(uuid.uuid4()),
            organization_id=seller_camera.id,
            email="seller3@gmail.com",
            hashed_password=DEMO_PASSWORD_HASH,
            full_name="Dr. Elena Rostova (Optics VP)",
            role="seller_rep",
            department="Precision Imaging Solutions",
        ),
    ]
    db.add_all(users)
    db.commit()

    # 4. Create Components (Smartphone Hardware BOM)
    comp_display = Component(
        id=str(uuid.uuid4()),
        organization_id=buyer_org.id,
        name='6.7" 120Hz AMOLED Flexible Display',
        category="Display",
        sku="COMP-DISP-OLED-67",
        unit_of_measure="panels",
        target_unit_price=820.00,
        monthly_demand=120000.0,
        criticality="critical",
        specifications_json={"resolution": "3200x1440", "refresh_rate": "120Hz LTPO", "peak_brightness": "2600 nits"},
    )
    comp_ram = Component(
        id=str(uuid.uuid4()),
        organization_id=buyer_org.id,
        name="LPDDR5X 16GB 8533Mbps DRAM",
        category="RAM",
        sku="COMP-RAM-LPDDR5X-16G",
        unit_of_measure="chips",
        target_unit_price=450.00,
        monthly_demand=150000.0,
        criticality="critical",
        specifications_json={"capacity": "16GB", "bandwidth": "8533 Mbps", "die_process": "1b nm EUV"},
    )
    comp_camera = Component(
        id=str(uuid.uuid4()),
        organization_id=buyer_org.id,
        name="50MP 1/1.3-inch OIS Primary Camera Sensor",
        category="Camera",
        sku="COMP-CAM-50MP-OIS",
        unit_of_measure="modules",
        target_unit_price=620.00,
        monthly_demand=100000.0,
        criticality="high",
        specifications_json={"sensor_size": "1/1.3-inch", "pixel_size": "1.2um", "ois": "Sensor-shift 5-axis"},
    )
    comp_battery = Component(
        id=str(uuid.uuid4()),
        organization_id=buyer_org.id,
        name="5000mAh Dual-Cell Silicon-Carbon Battery",
        category="Battery",
        sku="COMP-BAT-5000MAH-SIC",
        unit_of_measure="packs",
        target_unit_price=280.00,
        monthly_demand=130000.0,
        criticality="high",
        specifications_json={"capacity": "5000mAh", "fast_charge": "120W SuperVOOC", "cycles": "1600 cycles to 80%"},
    )
    comp_processor = Component(
        id=str(uuid.uuid4()),
        organization_id=buyer_org.id,
        name="4nm 5G Ultra Octa-Core Application Processor",
        category="Processor",
        sku="COMP-CPU-4NM-OCTA",
        unit_of_measure="processors",
        target_unit_price=1450.00,
        monthly_demand=80000.0,
        criticality="critical",
        specifications_json={"process": "TSMC 4nm N4P", "cores": "1x Cortex-X4 + 5x A720 + 2x A520", "modem": "5G Sub-6 & mmWave"},
    )

    db.add_all([comp_display, comp_ram, comp_camera, comp_battery, comp_processor])
    db.commit()

    # 5. Create Supplier Profiles (Realistic Directory with 3 per major component)
    suppliers = [
        # Displays
        SupplierProfile(
            id=str(uuid.uuid4()),
            seller_org_id=seller_display.id,
            name="Lumina Optronics Co.",
            category="Display",
            location="Suwon, South Korea / Bengaluru Hub",
            lat=12.9716,
            lng=77.5946,
            tier="Tier-1",
            reliability_score=0.96,
            quality_rating=97.5,
            financial_stability_score=94.0,
            status="active",
        ),
        SupplierProfile(
            id=str(uuid.uuid4()),
            name="VisionTech OLED Solutions",
            category="Display",
            location="Shenzhen, China / Chennai Logistics Park",
            lat=13.0827,
            lng=80.2707,
            tier="Tier-1",
            reliability_score=0.94,
            quality_rating=95.0,
            financial_stability_score=91.0,
            status="active",
        ),
        SupplierProfile(
            id=str(uuid.uuid4()),
            name="ApexScreen Display Works",
            category="Display",
            location="Hsinchu Science Park, Taiwan",
            lat=24.7827,
            lng=120.9976,
            tier="Backup",
            reliability_score=0.97,
            quality_rating=98.0,
            financial_stability_score=96.0,
            status="active",
        ),

        # RAM
        SupplierProfile(
            id=str(uuid.uuid4()),
            seller_org_id=seller_ram.id,
            name="Micronix Semiconductor Ltd.",
            category="RAM",
            location="Taichung / Noida Electronic City",
            lat=28.5355,
            lng=77.3910,
            tier="Tier-1",
            reliability_score=0.97,
            quality_rating=98.2,
            financial_stability_score=95.0,
            status="active",
        ),
        SupplierProfile(
            id=str(uuid.uuid4()),
            name="Hynix Dynamics Corp",
            category="RAM",
            location="Icheon, South Korea",
            lat=37.2723,
            lng=127.4350,
            tier="Tier-1",
            reliability_score=0.95,
            quality_rating=96.0,
            financial_stability_score=93.0,
            status="active",
        ),
        SupplierProfile(
            id=str(uuid.uuid4()),
            name="Quantum Memory Devices",
            category="RAM",
            location="Singapore Semiconductor Park",
            lat=1.3521,
            lng=103.8198,
            tier="Backup",
            reliability_score=0.93,
            quality_rating=94.5,
            financial_stability_score=90.0,
            status="active",
        ),

        # Cameras
        SupplierProfile(
            id=str(uuid.uuid4()),
            seller_org_id=seller_camera.id,
            name="OptiCore Sensor Labs",
            category="Camera",
            location="Yokohama, Japan / Hyderabad Tech Center",
            lat=17.3850,
            lng=78.4867,
            tier="Tier-1",
            reliability_score=0.98,
            quality_rating=99.0,
            financial_stability_score=97.0,
            status="active",
        ),
        SupplierProfile(
            id=str(uuid.uuid4()),
            name="Precision Photonics Systems",
            category="Camera",
            location="Seoul, South Korea",
            lat=37.5665,
            lng=126.9780,
            tier="Tier-1",
            reliability_score=0.95,
            quality_rating=96.5,
            financial_stability_score=92.0,
            status="active",
        ),

        # Batteries
        SupplierProfile(
            id=str(uuid.uuid4()),
            seller_org_id=seller_battery.id,
            name="Voltix Energy Systems",
            category="Battery",
            location="Dongguan, China / Sriperumbudur Fab",
            lat=12.9866,
            lng=79.9482,
            tier="Tier-1",
            reliability_score=0.96,
            quality_rating=96.0,
            financial_stability_score=92.0,
            status="active",
        ),

        # Processors
        SupplierProfile(
            id=str(uuid.uuid4()),
            seller_org_id=seller_processor.id,
            name="Krypton Silicon Fab",
            category="Processor",
            location="Tainan Science Park, Taiwan",
            lat=23.1118,
            lng=120.2858,
            tier="Tier-1",
            reliability_score=0.99,
            quality_rating=99.5,
            financial_stability_score=98.0,
            status="active",
        ),
    ]

    db.add_all(suppliers)
    db.commit()

    supp_map = {s.name: s for s in suppliers}

    # 6. Supplier Catalog Entries (Live Commercial Terms & Private Margins)
    catalog_entries = [
        # Display Catalog
        SupplierCatalogItem(
            supplier_profile_id=supp_map["Lumina Optronics Co."].id,
            component_id=comp_display.id,
            unit_price=820.00,
            lead_time_days=7,
            min_order_qty=5000.0,
            monthly_capacity=220000.0,
            logistics_cost_per_unit=12.0,
            internal_unit_cost=680.00,  # Private seller floor
            floor_margin_percent=12.0,
            payment_terms="Net 30",
            quality_grade="Grade A+ Samsung AMOLED Standard",
        ),
        SupplierCatalogItem(
            supplier_profile_id=supp_map["VisionTech OLED Solutions"].id,
            component_id=comp_display.id,
            unit_price=805.00,
            lead_time_days=9,
            min_order_qty=10000.0,
            monthly_capacity=180000.0,
            logistics_cost_per_unit=16.0,
            internal_unit_cost=660.00,
            floor_margin_percent=10.0,
            payment_terms="Net 45",
            quality_grade="Grade A BOE Equivalent",
        ),
        SupplierCatalogItem(
            supplier_profile_id=supp_map["ApexScreen Display Works"].id,
            component_id=comp_display.id,
            unit_price=850.00,
            lead_time_days=6,
            min_order_qty=2000.0,
            monthly_capacity=140000.0,
            logistics_cost_per_unit=14.0,
            internal_unit_cost=710.00,
            floor_margin_percent=14.0,
            payment_terms="Net 30",
            quality_grade="Grade A++ Reference Display",
        ),

        # RAM Catalog
        SupplierCatalogItem(
            supplier_profile_id=supp_map["Micronix Semiconductor Ltd."].id,
            component_id=comp_ram.id,
            unit_price=450.00,
            lead_time_days=6,
            min_order_qty=10000.0,
            monthly_capacity=300000.0,
            logistics_cost_per_unit=8.0,
            internal_unit_cost=360.00,
            floor_margin_percent=15.0,
            payment_terms="Net 30",
            quality_grade="JEDEC High-Speed Verified",
        ),
        SupplierCatalogItem(
            supplier_profile_id=supp_map["Hynix Dynamics Corp"].id,
            component_id=comp_ram.id,
            unit_price=442.00,
            lead_time_days=8,
            min_order_qty=15000.0,
            monthly_capacity=250000.0,
            logistics_cost_per_unit=9.5,
            internal_unit_cost=355.00,
            floor_margin_percent=12.0,
            payment_terms="Net 45",
            quality_grade="JEDEC Standard",
        ),

        # Camera Catalog
        SupplierCatalogItem(
            supplier_profile_id=supp_map["OptiCore Sensor Labs"].id,
            component_id=comp_camera.id,
            unit_price=620.00,
            lead_time_days=8,
            min_order_qty=5000.0,
            monthly_capacity=160000.0,
            logistics_cost_per_unit=11.0,
            internal_unit_cost=490.00,
            floor_margin_percent=15.0,
            payment_terms="Net 30",
            quality_grade="Sony IMX Certified",
        ),

        # Battery Catalog
        SupplierCatalogItem(
            supplier_profile_id=supp_map["Voltix Energy Systems"].id,
            component_id=comp_battery.id,
            unit_price=280.00,
            lead_time_days=7,
            min_order_qty=10000.0,
            monthly_capacity=280000.0,
            logistics_cost_per_unit=15.0,
            internal_unit_cost=220.00,
            floor_margin_percent=14.0,
            payment_terms="Net 30",
            quality_grade="UL / UN38.3 Flight Certified",
        ),

        # Processor Catalog
        SupplierCatalogItem(
            supplier_profile_id=supp_map["Krypton Silicon Fab"].id,
            component_id=comp_processor.id,
            unit_price=1450.00,
            lead_time_days=10,
            min_order_qty=25000.0,
            monthly_capacity=120000.0,
            logistics_cost_per_unit=20.0,
            internal_unit_cost=1180.00,
            floor_margin_percent=16.0,
            payment_terms="Letter of Credit / Net 30",
            quality_grade="AEC-Q100 Telecom Standard",
        ),
    ]

    db.add_all(catalog_entries)
    db.commit()

    # 7. Sourcing Priorities (Derived via MCDA Formula)
    priorities = [
        # Display Priorities
        SupplierPriority(
            buyer_org_id=buyer_org.id,
            component_id=comp_display.id,
            supplier_profile_id=supp_map["Lumina Optronics Co."].id,
            priority_tier=1,
            composite_score=94.5,
            price_score=91.0,
            lead_time_score=93.0,
            reliability_score=96.0,
            quality_score=97.5,
            switching_cost=0.0,
            is_active_allocation=True,
            allocation_percent=70.0,
            recommendation_summary="Primary Supplier: Optimal balance of 7-day lead time, 96% reliability, and low landed logistics cost.",
        ),
        SupplierPriority(
            buyer_org_id=buyer_org.id,
            component_id=comp_display.id,
            supplier_profile_id=supp_map["VisionTech OLED Solutions"].id,
            priority_tier=2,
            composite_score=91.2,
            price_score=94.0,  # Lower price ₹805
            lead_time_score=85.0,  # 9d lead time
            reliability_score=94.0,
            quality_score=95.0,
            switching_cost=45000.0,
            is_active_allocation=True,
            allocation_percent=30.0,
            recommendation_summary="Secondary Backup: Highly cost competitive at ₹805/unit with +2d lead time buffer.",
        ),
        SupplierPriority(
            buyer_org_id=buyer_org.id,
            component_id=comp_display.id,
            supplier_profile_id=supp_map["ApexScreen Display Works"].id,
            priority_tier=3,
            composite_score=87.8,
            price_score=84.0,
            lead_time_score=98.0,  # 6d lead time
            reliability_score=97.0,
            quality_score=98.0,
            switching_cost=75000.0,
            is_active_allocation=False,
            allocation_percent=0.0,
            recommendation_summary="Tertiary Emergency Backup: Fastest delivery (6d) and maximum reliability, reserved for disruption mitigation.",
        ),

        # RAM Priority
        SupplierPriority(
            buyer_org_id=buyer_org.id,
            component_id=comp_ram.id,
            supplier_profile_id=supp_map["Micronix Semiconductor Ltd."].id,
            priority_tier=1,
            composite_score=96.0,
            price_score=93.0,
            lead_time_score=95.0,
            reliability_score=97.0,
            quality_score=98.2,
            switching_cost=0.0,
            is_active_allocation=True,
            allocation_percent=100.0,
            recommendation_summary="Sole Tier-1 Allocation: 97% reliability, 6d lead time, verified JEDEC performance.",
        ),
    ]
    db.add_all(priorities)
    db.commit()

    # 8. Seed Governance Approval Policies
    policies = [
        ApprovalPolicy(
            org_id=buyer_org.id,
            rule_id="POL_HIGH_PO_VALUE",
            name="Executive PO Approval Ceiling",
            description="Purchase orders exceeding ₹5,000,000 require human VP/Director authorization.",
            condition_type="max_po_value",
            threshold_value=5000000.0,
            action_type="requires_approval",
        ),
        ApprovalPolicy(
            org_id=buyer_org.id,
            rule_id="POL_PRICE_INCREASE_CEILING",
            name="Supplier Price Hike Alert",
            description="Reallocations or quote increases exceeding 15.0% must undergo human review.",
            condition_type="price_increase_pct",
            threshold_value=15.0,
            action_type="requires_approval",
        ),
        ApprovalPolicy(
            org_id=buyer_org.id,
            rule_id="POL_MIN_RELIABILITY",
            name="Minimum Supplier Reliability Standard",
            description="Suppliers with historical reliability below 90.0% are blocked from auto-selection.",
            condition_type="min_reliability",
            threshold_value=0.90,
            action_type="reject",
        ),
        ApprovalPolicy(
            org_id=buyer_org.id,
            rule_id="POL_SINGLE_SOURCE_CAP",
            name="Dual-Sourcing Risk Concentration Policy",
            description="No single supplier may be allocated more than 65% of critical component volume unless granted executive waiver.",
            condition_type="max_single_source_pct",
            threshold_value=0.65,
            action_type="warning",
        ),
    ]
    db.add_all(policies)
    db.commit()

    # 9. Initial Seed Purchase Orders
    po1 = EnterprisePurchaseOrder(
        po_number="PO-2026-DISPLAY-001",
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_display.id,
        supplier_profile_id=supp_map["Lumina Optronics Co."].id,
        component_id=comp_display.id,
        quantity=84000.0,
        unit_price=820.00,
        total_amount=68880000.00,
        lead_time_days=7,
        delivery_date=datetime.now(timezone.utc) + timedelta(days=7),
        status="in_transit",
        approval_status="approved",
    )
    po2 = EnterprisePurchaseOrder(
        po_number="PO-2026-RAM-002",
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_ram.id,
        supplier_profile_id=supp_map["Micronix Semiconductor Ltd."].id,
        component_id=comp_ram.id,
        quantity=150000.0,
        unit_price=450.00,
        total_amount=67500000.00,
        lead_time_days=6,
        delivery_date=datetime.now(timezone.utc) + timedelta(days=6),
        status="in_transit",
        approval_status="approved",
    )
    po3 = EnterprisePurchaseOrder(
        po_number="PO-2026-CAM-003",
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_camera.id,
        supplier_profile_id=supp_map["OptiCore Sensor Labs"].id,
        component_id=comp_camera.id,
        quantity=20000.0,
        unit_price=620.00,
        total_amount=12400000.00,
        lead_time_days=9,
        delivery_date=datetime.now(timezone.utc) + timedelta(days=9),
        status="acknowledged",
        approval_status="approved",
    )
    po4 = EnterprisePurchaseOrder(
        po_number="PO-2026-BATT-004",
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_battery.id,
        supplier_profile_id=supp_map["Voltix Energy Systems"].id,
        component_id=comp_battery.id,
        quantity=50000.0,
        unit_price=280.00,
        total_amount=14000000.00,
        lead_time_days=5,
        delivery_date=datetime.now(timezone.utc) + timedelta(days=5),
        status="in_transit",
        approval_status="approved",
    )
    po5 = EnterprisePurchaseOrder(
        po_number="PO-2026-PROC-005",
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_processor.id,
        supplier_profile_id=supp_map["Krypton Silicon Fab"].id,
        component_id=comp_processor.id,
        quantity=10000.0,
        unit_price=1450.00,
        total_amount=14500000.00,
        lead_time_days=14,
        delivery_date=datetime.now(timezone.utc) + timedelta(days=14),
        status="approved",
        approval_status="approved",
    )
    db.add_all([po1, po2, po3, po4, po5])
    db.commit()

    # 10. Audit Event & Notifications
    audit_init = AuditEvent(
        org_id=buyer_org.id,
        actor="SYSTEM_INIT",
        actor_type="system",
        action="SEED_DATA_INITIALIZATION",
        entity_type="Organization",
        entity_id=buyer_org.id,
        correlation_id=f"corr_init_{int(time.time())}",
        reason="Initialized enterprise mobile manufacturing BOM, suppliers, and governance policies.",
    )
    notif1 = Notification(
        org_id=buyer_org.id,
        title="Lumina Optronics Active Allocation",
        message="Display component BOM secured at ₹820/unit with 70% primary allocation.",
        severity="success",
    )
    notif2 = Notification(
        org_id=buyer_org.id,
        title="Supplier Monitoring Active",
        message="Continuous market monitoring scanning for price spikes, lead-time drift, and weather disruptions.",
        severity="info",
    )
    db.add_all([audit_init, notif1, notif2])
    db.commit()

    # 11. Priority Weights (Dynamic MCDA Config)
    prio_weights = PriorityWeights(
        org_id=buyer_org.id,
        weight_price=0.30,
        weight_reliability=0.25,
        weight_lead_time=0.15,
        weight_capacity=0.10,
        weight_quality=0.10,
        weight_logistics=0.05,
        weight_risk=0.05,
        weight_switching_cost=0.00,
    )
    db.add(prio_weights)
    db.commit()

    # 12. Active Seed RFQ and Quotations with Volume Tiers & Versions
    rfq_disp = RFQ(
        id=str(uuid.uuid4()),
        buyer_org_id=buyer_org.id,
        rfq_number="RFQ-2026-DISPLAY-001",
        component_id=comp_display.id,
        target_quantity=100000.0,
        required_delivery_date=datetime.now(timezone.utc) + timedelta(days=14),
        target_price=820.0,
        specifications_summary="6.7-inch 120Hz LTPO AMOLED, 2800x1260 resolution, 2600 nits peak brightness, DCI-P3 100% color gamut.",
        status="sent",
    )
    db.add(rfq_disp)
    db.commit()

    # RFQ Recipients
    db.add_all([
        RFQRecipient(rfq_id=rfq_disp.id, seller_org_id=seller_display.id, supplier_profile_id=supp_map["Lumina Optronics Co."].id, status="responded"),
        RFQRecipient(rfq_id=rfq_disp.id, seller_org_id=seller_visiontech.id, supplier_profile_id=supp_map["VisionTech OLED Solutions"].id, status="responded"),
        RFQRecipient(rfq_id=rfq_disp.id, seller_org_id=seller_apexscreen.id, supplier_profile_id=supp_map["ApexScreen Display Works"].id, status="responded"),
    ])
    db.commit()

    # Quotations with volume tiers
    q1 = Quotation(
        id=str(uuid.uuid4()),
        rfq_id=rfq_disp.id,
        seller_org_id=seller_display.id,
        supplier_profile_id=supp_map["Lumina Optronics Co."].id,
        component_id=comp_display.id,
        quote_number="Q-1024-LUMINA",
        unit_price=820.0,
        total_price=96760000.0,  # Landed with tax
        available_quantity=150000.0,
        lead_time_days=7,
        min_order_qty=1000.0,
        logistics_cost=15.0,
        packaging_cost=8.0,
        tax_rate_percent=18.0,
        payment_terms="Net 30",
        delivery_terms="FOB Origin",
        version_number=2,
        volume_tiers_json=[
            {"min_quantity": 100, "max_quantity": 999, "unit_price": 850.0},
            {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 820.0},
            {"min_quantity": 10000, "max_quantity": None, "unit_price": 790.0},
        ],
        status="submitted",
        breakdown_json={
            "base_unit_price": 820.0,
            "effective_unit_price": 790.0,
            "quantity": 100000.0,
            "total_landed_cost": 96760000.0,
            "effective_landed_unit_cost": 967.6,
            "logistics_total": 1500000.0,
            "packaging_total": 800000.0,
            "tax_amount": 14364000.0,
        },
    )

    q2 = Quotation(
        id=str(uuid.uuid4()),
        rfq_id=rfq_disp.id,
        seller_org_id=seller_visiontech.id,
        supplier_profile_id=supp_map["VisionTech OLED Solutions"].id,
        component_id=comp_display.id,
        quote_number="Q-1025-VISION",
        unit_price=805.0,
        total_price=95875000.0,
        available_quantity=200000.0,
        lead_time_days=9,
        min_order_qty=5000.0,
        logistics_cost=22.0,
        packaging_cost=10.0,
        tax_rate_percent=18.0,
        payment_terms="Net 45",
        delivery_terms="CIF Bengaluru",
        version_number=1,
        volume_tiers_json=[
            {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 825.0},
            {"min_quantity": 10000, "max_quantity": None, "unit_price": 805.0},
        ],
        status="submitted",
        breakdown_json={
            "base_unit_price": 805.0,
            "effective_unit_price": 805.0,
            "quantity": 100000.0,
            "total_landed_cost": 95875000.0,
            "effective_landed_unit_cost": 958.75,
        },
    )

    q3 = Quotation(
        id=str(uuid.uuid4()),
        rfq_id=rfq_disp.id,
        seller_org_id=seller_apexscreen.id,
        supplier_profile_id=supp_map["ApexScreen Display Works"].id,
        component_id=comp_display.id,
        quote_number="Q-1026-APEX",
        unit_price=850.0,
        total_price=101185000.0,
        available_quantity=100000.0,
        lead_time_days=6,
        min_order_qty=10000.0,
        logistics_cost=18.0,
        packaging_cost=10.0,
        tax_rate_percent=18.0,
        payment_terms="Net 30",
        delivery_terms="FOB Origin",
        version_number=1,
        status="submitted",
    )
    db.add_all([q1, q2, q3])
    db.commit()

    # Historical version for q1
    qv1 = QuotationVersion(
        quotation_id=q1.id,
        version_number=1,
        unit_price=850.0,
        total_price=100300000.0,
        landed_unit_cost=1003.0,
        volume_tiers_json=[{"min_quantity": 100, "max_quantity": None, "unit_price": 850.0}],
        logistics_cost=15.0,
        packaging_cost=8.0,
        tax_rate_percent=18.0,
        payment_terms="Net 30",
        delivery_terms="FOB Origin",
        validity_days=30,
        lead_time_days=8,
        min_order_qty=1000.0,
        change_reason="Initial RFQ quotation before volume tier negotiation",
        changed_by_name="Seller Rep",
        created_at=datetime.now(timezone.utc) - timedelta(days=2),
    )
    db.add(qv1)
    db.commit()

    # RFQ for RAM
    rfq_ram = RFQ(
        id=str(uuid.uuid4()),
        buyer_org_id=buyer_org.id,
        rfq_number="RFQ-2026-RAM-002",
        component_id=comp_ram.id,
        target_quantity=40000.0,
        required_delivery_date=datetime.now(timezone.utc) + timedelta(days=10),
        target_price=430.0,
        specifications_summary="16GB LPDDR5X-8533, 1.05V, BGA-315 pin configuration.",
        status="sent",
    )
    db.add(rfq_ram)
    db.commit()

    db.add_all([
        RFQRecipient(rfq_id=rfq_ram.id, seller_org_id=seller_ram.id, supplier_profile_id=supp_map["Micronix Semiconductor Ltd."].id, status="responded"),
    ])
    db.commit()

    q_ram1 = Quotation(
        id=str(uuid.uuid4()),
        rfq_id=rfq_ram.id,
        seller_org_id=seller_ram.id,
        supplier_profile_id=supp_map["Micronix Semiconductor Ltd."].id,
        component_id=comp_ram.id,
        quote_number="Q-2026-MICRONIX-01",
        unit_price=450.0,
        total_price=18000000.0,
        available_quantity=150000.0,
        lead_time_days=6,
        min_order_qty=5000.0,
        logistics_cost=8.0,
        payment_terms="Net 45",
        delivery_terms="FOB Origin",
        version_number=1,
        status="negotiating",
    )
    db.add(q_ram1)
    db.commit()

    # RFQ for Camera
    rfq_cam = RFQ(
        id=str(uuid.uuid4()),
        buyer_org_id=buyer_org.id,
        rfq_number="RFQ-2026-CAMERA-003",
        component_id=comp_camera.id,
        target_quantity=20000.0,
        required_delivery_date=datetime.now(timezone.utc) + timedelta(days=12),
        target_price=595.0,
        specifications_summary="50MP OIS sensor module, 1/1.3 inch optical format, f/1.8 aperture lens.",
        status="sent",
    )
    db.add(rfq_cam)
    db.commit()

    db.add_all([
        RFQRecipient(rfq_id=rfq_cam.id, seller_org_id=seller_camera.id, supplier_profile_id=supp_map["OptiCore Sensor Labs"].id, status="responded"),
    ])
    db.commit()

    q_cam1 = Quotation(
        id=str(uuid.uuid4()),
        rfq_id=rfq_cam.id,
        seller_org_id=seller_camera.id,
        supplier_profile_id=supp_map["OptiCore Sensor Labs"].id,
        component_id=comp_camera.id,
        quote_number="Q-2026-OPTICORE-01",
        unit_price=620.0,
        total_price=12400000.0,
        available_quantity=80000.0,
        lead_time_days=12,
        min_order_qty=2000.0,
        logistics_cost=12.0,
        payment_terms="Net 30",
        delivery_terms="FOB Origin",
        version_number=1,
        status="negotiating",
    )
    db.add(q_cam1)
    db.commit()

    # 12B. Seed Active & Agreed Negotiations with Full Message Exchanges
    # 1. Display Negotiation (Lumina Optronics Co.)
    neg1 = Negotiation(
        id=str(uuid.uuid4()),
        rfq_id=rfq_disp.id,
        quotation_id=q1.id,
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_display.id,
        initial_quoted_price=820.0,
        current_offered_price=800.0,
        target_unit_price=790.0,
        agreed_unit_price=800.0,
        status="agreed",
        current_round=3,
        max_rounds=4,
        created_at=datetime.now(timezone.utc) - timedelta(days=3),
    )
    db.add(neg1)
    db.commit()

    m1_1 = NegotiationMessage(
        negotiation_id=neg1.id,
        sender_type="seller_agent",
        round_number=1,
        proposed_unit_price=820.0,
        proposed_quantity=100000.0,
        proposed_lead_time=7,
        message_text="Official quotation submitted at ₹820.00/unit based on 100,000 units target with guaranteed 7-day lead time.",
        structured_terms={"unit_price": 820.0, "lead_time_days": 7, "delivery_terms": "FOB Origin"},
        created_at=datetime.now(timezone.utc) - timedelta(days=3),
    )
    m1_2 = NegotiationMessage(
        negotiation_id=neg1.id,
        sender_type="buyer_agent",
        round_number=1,
        proposed_unit_price=790.0,
        proposed_quantity=100000.0,
        proposed_lead_time=7,
        message_text="Buyer counteroffer: We are committing to 100k units baseline with potential 50k upside. Target unit price is ₹790.00.",
        structured_terms={"unit_price": 790.0, "volume_commitment": 100000},
        created_at=datetime.now(timezone.utc) - timedelta(days=2, hours=18),
    )
    m1_3 = NegotiationMessage(
        negotiation_id=neg1.id,
        sender_type="seller_agent",
        round_number=2,
        proposed_unit_price=805.0,
        proposed_quantity=100000.0,
        proposed_lead_time=7,
        message_text="Seller revised offer: We can offer ₹805.00/unit under our Tier-2 volume pricing with Net 30 payment terms.",
        structured_terms={"unit_price": 805.0, "payment_terms": "Net 30"},
        created_at=datetime.now(timezone.utc) - timedelta(days=2, hours=6),
    )
    m1_4 = NegotiationMessage(
        negotiation_id=neg1.id,
        sender_type="buyer_agent",
        round_number=2,
        proposed_unit_price=800.0,
        proposed_quantity=84000.0,
        proposed_lead_time=7,
        message_text="Can we settle at ₹800.00/unit flat? If agreeable, we will issue immediate PO for the initial 84,000 units.",
        structured_terms={"unit_price": 800.0, "initial_po_units": 84000},
        created_at=datetime.now(timezone.utc) - timedelta(days=1, hours=20),
    )
    m1_5 = NegotiationMessage(
        negotiation_id=neg1.id,
        sender_type="seller_agent",
        round_number=3,
        proposed_unit_price=800.0,
        proposed_quantity=84000.0,
        proposed_lead_time=7,
        message_text="Terms accepted. We agree to ₹800.00/unit with priority factory slotting at Suwon plant.",
        structured_terms={"unit_price": 800.0, "status": "accepted"},
        created_at=datetime.now(timezone.utc) - timedelta(days=1, hours=12),
    )
    db.add_all([m1_1, m1_2, m1_3, m1_4, m1_5])
    db.commit()

    # 2. RAM Quotation Negotiation (Micronix Semiconductor Ltd.)
    neg2 = Negotiation(
        id=str(uuid.uuid4()),
        rfq_id=rfq_ram.id,
        quotation_id=q_ram1.id,
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_ram.id,
        initial_quoted_price=450.0,
        current_offered_price=440.0,
        target_unit_price=430.0,
        agreed_unit_price=440.0,
        status="agreed",
        current_round=2,
        max_rounds=3,
        created_at=datetime.now(timezone.utc) - timedelta(days=2),
    )
    db.add(neg2)
    db.commit()

    m2_1 = NegotiationMessage(
        negotiation_id=neg2.id,
        sender_type="seller_agent",
        round_number=1,
        proposed_unit_price=450.0,
        proposed_quantity=40000.0,
        proposed_lead_time=6,
        message_text="Initial quote of ₹450.00/unit for 16GB LPDDR5X modules with standard 6-day lead time.",
        structured_terms={"unit_price": 450.0, "lead_time_days": 6},
        created_at=datetime.now(timezone.utc) - timedelta(days=2),
    )
    m2_2 = NegotiationMessage(
        negotiation_id=neg2.id,
        sender_type="buyer_agent",
        round_number=1,
        proposed_unit_price=430.0,
        proposed_quantity=40000.0,
        proposed_lead_time=6,
        message_text="Market benchmark indicates ₹430.00/unit for this DRAM grade. Propose ₹430/unit for 40,000 units.",
        structured_terms={"unit_price": 430.0, "quantity": 40000},
        created_at=datetime.now(timezone.utc) - timedelta(days=1, hours=16),
    )
    m2_3 = NegotiationMessage(
        negotiation_id=neg2.id,
        sender_type="seller_agent",
        round_number=2,
        proposed_unit_price=440.0,
        proposed_quantity=40000.0,
        proposed_lead_time=6,
        message_text="Counteroffer: Best rate we can approve is ₹440.00/unit with a 40,000 unit volume commitment.",
        structured_terms={"unit_price": 440.0, "volume_commitment": 40000},
        created_at=datetime.now(timezone.utc) - timedelta(days=1, hours=4),
    )
    m2_4 = NegotiationMessage(
        negotiation_id=neg2.id,
        sender_type="buyer_agent",
        round_number=2,
        proposed_unit_price=440.0,
        proposed_quantity=40000.0,
        proposed_lead_time=6,
        message_text="Agreed at ₹440.00/unit. Proceeding to formal award and PO generation.",
        structured_terms={"unit_price": 440.0, "status": "accepted"},
        created_at=datetime.now(timezone.utc) - timedelta(hours=18),
    )
    db.add_all([m2_1, m2_2, m2_3, m2_4])
    db.commit()

    # 3. Camera Sensor Negotiation (OptiCore Sensor Labs)
    neg3 = Negotiation(
        id=str(uuid.uuid4()),
        rfq_id=rfq_cam.id,
        quotation_id=q_cam1.id,
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_camera.id,
        initial_quoted_price=620.0,
        current_offered_price=605.0,
        target_unit_price=595.0,
        status="active",
        current_round=2,
        max_rounds=4,
        created_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db.add(neg3)
    db.commit()

    m3_1 = NegotiationMessage(
        negotiation_id=neg3.id,
        sender_type="seller_agent",
        round_number=1,
        proposed_unit_price=620.0,
        proposed_quantity=20000.0,
        proposed_lead_time=12,
        message_text="OptiCore 50MP OIS sensor modules quoted at ₹620.00/unit with 12-day dispatch timeline.",
        structured_terms={"unit_price": 620.0, "lead_time_days": 12},
        created_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    m3_2 = NegotiationMessage(
        negotiation_id=neg3.id,
        sender_type="buyer_agent",
        round_number=1,
        proposed_unit_price=595.0,
        proposed_quantity=20000.0,
        proposed_lead_time=8,
        message_text="Our assembly line beta requires 8-day lead time. Can you expedite dispatch and match ₹595.00/unit?",
        structured_terms={"unit_price": 595.0, "lead_time_days": 8},
        created_at=datetime.now(timezone.utc) - timedelta(hours=14),
    )
    m3_3 = NegotiationMessage(
        negotiation_id=neg3.id,
        sender_type="seller_agent",
        round_number=2,
        proposed_unit_price=605.0,
        proposed_quantity=20000.0,
        proposed_lead_time=9,
        message_text="We can commit to 9 days by utilizing express air-freight corridors if unit price is ₹605.00.",
        structured_terms={"unit_price": 605.0, "lead_time_days": 9},
        created_at=datetime.now(timezone.utc) - timedelta(hours=4),
    )
    db.add_all([m3_1, m3_2, m3_3])
    db.commit()

    # 13. Enterprise Supply Contracts
    ctr1 = EnterpriseContract(
        contract_number="CTR-2026-LUMINA-DISP",
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_display.id,
        supplier_profile_id=supp_map["Lumina Optronics Co."].id,
        component_id=comp_display.id,
        title="Annual Strategic Display Supply Master Agreement",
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
        notes="Strategic Tier-1 contract covering 70% baseline production requirements.",
    )
    ctr2 = EnterpriseContract(
        contract_number="CTR-2026-MICRONIX-RAM",
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_ram.id,
        supplier_profile_id=supp_map["Micronix Semiconductor Ltd."].id,
        component_id=comp_ram.id,
        title="LPDDR5X Memory Blanket Purchase Agreement",
        contracted_unit_price=450.0,
        volume_commitment=1200000.0,
        fulfilled_volume=150000.0,
        start_date=datetime.now(timezone.utc) - timedelta(days=340),
        end_date=datetime.now(timezone.utc) + timedelta(days=25),  # Expiring in 25 days -> alerts
        renewal_date=datetime.now(timezone.utc) + timedelta(days=10),
        discount_percent=2.5,
        payment_terms="Net 45",
        delivery_terms="FOB Origin",
        status="expiring_soon",
        notes="High-priority renewal required. Subject to global DRAM wafer allocation.",
    )
    ctr3 = EnterpriseContract(
        contract_number="CTR-2026-OPTICORE-CAM",
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_camera.id,
        supplier_profile_id=supp_map["OptiCore Sensor Labs"].id,
        component_id=comp_camera.id,
        title="50MP Camera Module Multi-Year Sourcing Agreement",
        contracted_unit_price=620.0,
        volume_commitment=500000.0,
        fulfilled_volume=120000.0,
        start_date=datetime.now(timezone.utc) - timedelta(days=90),
        end_date=datetime.now(timezone.utc) + timedelta(days=180),
        renewal_date=datetime.now(timezone.utc) + timedelta(days=150),
        discount_percent=4.0,
        payment_terms="Net 30",
        delivery_terms="FOB Origin",
        status="active",
        notes="High-performance optical image stabilization sensor allocation.",
    )
    ctr4 = EnterpriseContract(
        contract_number="CTR-2026-VOLTIX-BATT",
        buyer_org_id=buyer_org.id,
        seller_org_id=seller_battery.id,
        supplier_profile_id=supp_map["Voltix Energy Systems"].id,
        component_id=comp_battery.id,
        title="High-Density Li-Polymer Battery Blanket Purchase Agreement",
        contracted_unit_price=280.0,
        volume_commitment=600000.0,
        fulfilled_volume=300000.0,
        start_date=datetime.now(timezone.utc) - timedelta(days=150),
        end_date=datetime.now(timezone.utc) + timedelta(days=210),
        renewal_date=datetime.now(timezone.utc) + timedelta(days=180),
        discount_percent=5.0,
        payment_terms="Net 45",
        delivery_terms="CIF Bengaluru",
        status="active",
        notes="50% fulfilled volume milestone cleared. Safety buffer verified.",
    )
    db.add_all([ctr1, ctr2, ctr3, ctr4])
    db.commit()

    # 14. Shipments Attached to POs
    shipment1 = Shipment(
        purchase_order_id=po1.id,
        tracking_number="BD-EXP-89214710",
        carrier_name="BlueDart Aviation Express",
        shipping_method="Air Cargo",
        origin_location="Suwon Semiconductor Hub, South Korea",
        destination_location="Bengaluru Mobile Manufacturing Facility, India",
        quantity_shipped=84000.0,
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
    shipment2 = Shipment(
        purchase_order_id=po2.id,
        tracking_number="DELHIVERY-AIR-441209",
        carrier_name="Delhivery Freight Express",
        shipping_method="Air Cargo",
        origin_location="Hsinchu Science Park, Taiwan",
        destination_location="Bengaluru Mobile Manufacturing Facility, India",
        quantity_shipped=150000.0,
        transit_days=2,
        delay_days=0,
        shipped_at=datetime.now(timezone.utc) - timedelta(days=3),
        estimated_delivery_at=datetime.now(timezone.utc) - timedelta(days=1),
        actual_delivery_at=datetime.now(timezone.utc) - timedelta(days=1),
        status="delivered",
        tracking_events_json=[
            {"timestamp": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(), "location": "Taoyuan Airport Cargo Gate", "event": "Departed international facility"},
            {"timestamp": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(), "location": "Bengaluru Factory Dock 4", "event": "Delivered and signed by Inbound Logistics"},
        ],
    )
    shipment3 = Shipment(
        purchase_order_id=po3.id,
        tracking_number="BLUEDART-EXP-992144",
        carrier_name="BlueDart Aviation Express",
        shipping_method="Air Cargo",
        origin_location="Yokohama Sensor Hub, Japan",
        destination_location="Bengaluru Mobile Manufacturing Facility, India",
        quantity_shipped=20000.0,
        transit_days=3,
        delay_days=0,
        shipped_at=datetime.now(timezone.utc) - timedelta(days=2),
        estimated_delivery_at=datetime.now(timezone.utc) + timedelta(days=1),
        status="in_transit",
        tracking_events_json=[
            {"timestamp": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(), "location": "Narita Cargo Terminal", "event": "Departed international facility"},
            {"timestamp": datetime.now(timezone.utc).isoformat(), "location": "Mumbai Air Transit Center", "event": "Domestic corridor transit in progress"},
        ],
    )
    shipment4 = Shipment(
        purchase_order_id=po4.id,
        tracking_number="MAERSK-GND-110948",
        carrier_name="Maersk Intermodal Express",
        shipping_method="Ground Freight",
        origin_location="Chakan Industrial Park, Pune, India",
        destination_location="Bengaluru Mobile Manufacturing Facility, India",
        quantity_shipped=50000.0,
        transit_days=2,
        delay_days=0,
        shipped_at=datetime.now(timezone.utc) - timedelta(days=1),
        estimated_delivery_at=datetime.now(timezone.utc) + timedelta(days=1),
        status="in_transit",
        tracking_events_json=[
            {"timestamp": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(), "location": "Pune Hub Central", "event": "Dispatched via Western Express Highway"},
            {"timestamp": datetime.now(timezone.utc).isoformat(), "location": "Hosur Border Checkpost", "event": "Cleared inter-state commercial gate"},
        ],
    )
    db.add_all([shipment1, shipment2, shipment3, shipment4])
    db.commit()

    # 15. Supplier Historical Performance Records
    records = [
        # Lumina
        SupplierPerformanceRecord(
            supplier_profile_id=supp_map["Lumina Optronics Co."].id,
            buyer_org_id=buyer_org.id,
            period_label="2026-Q1",
            otif_rate_percent=96.5,
            quality_rejection_rate_percent=0.8,
            price_variance_percent=0.0,
            avg_lead_time_days=6.8,
            avg_delay_days=0.2,
            fill_rate_percent=99.1,
            order_accuracy_percent=99.5,
            response_time_hours=2.4,
            health_status="healthy",
            total_orders_evaluated=32,
        ),
        SupplierPerformanceRecord(
            supplier_profile_id=supp_map["Lumina Optronics Co."].id,
            buyer_org_id=buyer_org.id,
            period_label="2025-Q4",
            otif_rate_percent=95.8,
            quality_rejection_rate_percent=1.1,
            avg_lead_time_days=7.0,
            avg_delay_days=0.3,
            fill_rate_percent=98.5,
            order_accuracy_percent=99.0,
            response_time_hours=3.1,
            health_status="healthy",
            total_orders_evaluated=28,
        ),
        # VisionTech (Watch)
        SupplierPerformanceRecord(
            supplier_profile_id=supp_map["VisionTech OLED Solutions"].id,
            buyer_org_id=buyer_org.id,
            period_label="2026-Q1",
            otif_rate_percent=93.8,
            quality_rejection_rate_percent=2.3,
            price_variance_percent=1.2,
            avg_lead_time_days=9.2,
            avg_delay_days=0.8,
            fill_rate_percent=97.0,
            order_accuracy_percent=98.0,
            response_time_hours=4.5,
            health_status="watch",
            total_orders_evaluated=24,
        ),
        # Micronix
        SupplierPerformanceRecord(
            supplier_profile_id=supp_map["Micronix Semiconductor Ltd."].id,
            buyer_org_id=buyer_org.id,
            period_label="2026-Q1",
            otif_rate_percent=98.4,
            quality_rejection_rate_percent=0.3,
            price_variance_percent=-0.5,
            avg_lead_time_days=5.9,
            avg_delay_days=0.1,
            fill_rate_percent=99.8,
            order_accuracy_percent=99.9,
            response_time_hours=1.8,
            health_status="healthy",
            total_orders_evaluated=45,
        ),
    ]
    db.add_all(records)
    db.commit()

    # 16. Supplier Onboarding Requests
    onboarding = [
        SupplierOnboardingRequest(
            buyer_org_id=buyer_org.id,
            company_name="NexGen MicroLED Corp",
            contact_email="supply@nexgenmicroled.jp",
            category="Display",
            business_registration_no="JP-881920-KY",
            location="Kyoto Advanced Tech Park, Japan",
            capacity_monthly=40000.0,
            moq=1000.0,
            lead_time_days=8,
            certifications=["ISO-9001", "RoHS", "REACH", "Sony Green Partner"],
            status="under_review",
            review_notes="Evaluation in progress for upcoming high-efficiency compact wearable displays.",
        ),
        SupplierOnboardingRequest(
            buyer_org_id=buyer_org.id,
            company_name="TitanCell Lithium Tech",
            contact_email="partnerships@titancell.in",
            category="Battery",
            business_registration_no="IND-MH-442109",
            location="Chakan Industrial Corridor, Pune, India",
            capacity_monthly=120000.0,
            moq=2000.0,
            lead_time_days=5,
            certifications=["ISO-9001", "UL 1642", "BIS Certified", "UN 38.3"],
            status="approved",
            review_notes="Verified local manufacturing capabilities with rapid domestic dispatch.",
        ),
    ]
    db.add_all(onboarding)
    db.commit()

    # 17. Enterprise Documents
    docs = [
        EnterpriseDocument(
            org_id=buyer_org.id,
            title="6.7in AMOLED Display Technical Specifications v2.4.pdf",
            doc_type="product_specification",
            file_url="/documents/specs/6_7_amoled_display_v2_4.pdf",
            file_size_bytes=2450000,
            mime_type="application/pdf",
            version_number=2,
            related_entity_type="component",
            related_entity_id=comp_display.id,
        ),
        EnterpriseDocument(
            org_id=buyer_org.id,
            title="Lumina Optronics ISO-9001 & RoHS Compliance Audit.pdf",
            doc_type="certification",
            file_url="/documents/certs/lumina_iso9001_rohs.pdf",
            file_size_bytes=1180000,
            mime_type="application/pdf",
            related_entity_type="supplier",
            related_entity_id=supp_map["Lumina Optronics Co."].id,
        ),
        EnterpriseDocument(
            org_id=buyer_org.id,
            title="Master Supply Agreement - Apex Mobile & Lumina Optronics 2026.pdf",
            doc_type="contract",
            file_url="/documents/contracts/ctr_2026_lumina_disp.pdf",
            file_size_bytes=3820000,
            mime_type="application/pdf",
            related_entity_type="contract",
            related_entity_id=ctr1.id,
        ),
    ]
    db.add_all(docs)
    db.commit()

    # 18. Production Lines (Factory SCM Risk Graph)
    lines = [
        ProductionLine(
            org_id=buyer_org.id,
            name="Apex Flagship Line Alpha (Bengaluru Plant)",
            line_code="LINE-ALPHA-01",
            component_id=comp_display.id,
            daily_consumption_units=4000.0,
            status="operational",
        ),
        ProductionLine(
            org_id=buyer_org.id,
            name="Apex High-End Assembly Line Beta",
            line_code="LINE-BETA-02",
            component_id=comp_ram.id,
            daily_consumption_units=3500.0,
            status="operational",
        ),
        ProductionLine(
            org_id=buyer_org.id,
            name="Apex Imaging Integration Cell",
            line_code="CELL-CAM-03",
            component_id=comp_camera.id,
            daily_consumption_units=2500.0,
            status="operational",
        ),
        ProductionLine(
            org_id=buyer_org.id,
            name="Apex Power & Battery Pack Assembly Cell",
            line_code="CELL-BATT-04",
            component_id=comp_battery.id,
            daily_consumption_units=3000.0,
            status="operational",
        ),
        ProductionLine(
            org_id=buyer_org.id,
            name="Apex Mainboard SMT Surface Mount Line",
            line_code="LINE-SMT-05",
            component_id=comp_processor.id,
            daily_consumption_units=2000.0,
            status="operational",
        ),
    ]
    db.add_all(lines)
    db.commit()

    # 19. Customer Orders (Finished Goods Demand Commitments)
    orders = [
        CustomerOrder(
            org_id=buyer_org.id,
            customer_name="Reliance Retail Ltd.",
            order_number="ORD-REL-2026-9912",
            component_id=comp_display.id,
            committed_units=50000.0,
            delivery_deadline=datetime.now(timezone.utc) + timedelta(days=21),
            financial_value=18500000.0,
            status="confirmed",
        ),
        CustomerOrder(
            org_id=buyer_org.id,
            customer_name="Croma Electronics India",
            order_number="ORD-CRM-2026-3341",
            component_id=comp_ram.id,
            committed_units=30000.0,
            delivery_deadline=datetime.now(timezone.utc) + timedelta(days=28),
            financial_value=12200000.0,
            status="confirmed",
        ),
        CustomerOrder(
            org_id=buyer_org.id,
            customer_name="Tata Electronics Mega Hub",
            order_number="ORD-TATA-2026-5519",
            component_id=comp_camera.id,
            committed_units=25000.0,
            delivery_deadline=datetime.now(timezone.utc) + timedelta(days=18),
            financial_value=16500000.0,
            status="confirmed",
        ),
        CustomerOrder(
            org_id=buyer_org.id,
            customer_name="Flipkart Internet Pvt Ltd",
            order_number="ORD-FLIP-2026-8801",
            component_id=comp_battery.id,
            committed_units=40000.0,
            delivery_deadline=datetime.now(timezone.utc) + timedelta(days=25),
            financial_value=11500000.0,
            status="confirmed",
        ),
        CustomerOrder(
            org_id=buyer_org.id,
            customer_name="Amazon Retail India",
            order_number="ORD-AMZ-2026-1102",
            component_id=comp_processor.id,
            committed_units=15000.0,
            delivery_deadline=datetime.now(timezone.utc) + timedelta(days=30),
            financial_value=19800000.0,
            status="confirmed",
        ),
    ]
    db.add_all(orders)
    db.commit()

    # 20. Procurement Decision Ledger Entries (Explainable deterministic decisions)
    supp_b = supp_map.get("Micronix Semiconductor Ltd.", list(supp_map.values())[0])
    supp_disp = supp_map.get("Lumina Optronics Co.", list(supp_map.values())[0])
    supp_cam = supp_map.get("OptiCore Sensor Labs", list(supp_map.values())[0])
    supp_batt = supp_map.get("Voltix Energy Systems", list(supp_map.values())[0])

    dec1 = DecisionLedger(
        decision_id="DEC-2026-00491",
        organization_id=buyer_org.id,
        entity_type="sourcing_award",
        entity_id=comp_ram.id,
        trigger="RFQ-2026-RAM-002 Multi-Source Evaluation & MCDA Optimization",
        input_dataset_references={
            "quotation_matrix": {"version": "v2", "records": 2},
            "supplier_scorecard": {"version": "2026-Q1", "suppliers": ["Micronix", "SiliconFlow"]},
        },
        data_timestamps={"rfq_close": "2026-09-18T10:00:00Z", "quote_expiry": "2026-10-18T00:00:00Z"},
        data_freshness={"status": "current", "last_verified": "2026-09-18T10:00:00Z"},
        candidate_suppliers=[
            {"supplier_id": supp_b.id, "name": supp_b.name, "quoted_price": 440.0, "score": 0.94},
            {"supplier_id": "supp_sf", "name": "SiliconFlow Memory", "quoted_price": 465.0, "score": 0.88},
        ],
        rejected_candidates=[
            {"supplier_id": "supp_sf", "name": "SiliconFlow Memory", "reason": "Higher quoted unit cost (+₹25/unit) and lower OTIF reliability (91%)."},
        ],
        rejection_reasons=["Higher quoted unit cost (+₹25/unit)", "Lower historical OTIF reliability (91% vs 98.4%)"],
        constraints={
            "max_lead_time_days": 10,
            "min_supplier_reliability": 0.90,
            "max_acceptable_price": 480.0,
        },
        policy_version="v1.4",
        policy_result={
            "rules_checked": 6,
            "violations": 0,
            "requires_human_approval": False,
        },
        optimization_model="MCDA TOPSIS + Simplex LP Sourcing Allocation",
        optimization_parameters={"risk_penalty_weight": 0.40, "switching_cost_per_new_supplier": 50000.0},
        optimization_output={"primary_allocation_units": 40000.0, "supplier_awarded": supp_b.name},
        recommendation=f"Award 40,000 units of LPDDR5X RAM to {supp_b.name} at negotiated rate ₹440/unit.",
        expected_financial_impact=17600000.0,
        expected_operational_impact={"summary": "100% on-time assembly coverage for Apex Pro 16 production schedule."},
        human_approval_requirement=False,
        approver=users[0].full_name,
        final_decision="AWARDED",
        execution_result={"status": "SUCCESS", "detail": "PO-2026-RAM-002 generated and transmitted via EDI 850."},
    )

    dec2 = DecisionLedger(
        decision_id="DEC-2026-00492",
        organization_id=buyer_org.id,
        entity_type="sourcing_award",
        entity_id=comp_display.id,
        trigger="RFQ-2026-DISPLAY-001 Strategic Dual-Sourcing Allocation",
        input_dataset_references={
            "quotation_matrix": {"version": "v2", "records": 3},
            "supplier_scorecard": {"version": "2026-Q1", "suppliers": ["Lumina Optronics", "VisionTech OLED", "ApexScreen"]},
        },
        data_timestamps={"rfq_close": "2026-09-17T14:00:00Z", "quote_expiry": "2026-10-17T00:00:00Z"},
        data_freshness={"status": "current", "last_verified": "2026-09-17T14:00:00Z"},
        candidate_suppliers=[
            {"supplier_id": supp_disp.id, "name": supp_disp.name, "quoted_price": 820.0, "score": 0.96},
            {"supplier_id": supp_map["VisionTech OLED Solutions"].id, "name": "VisionTech OLED Solutions", "quoted_price": 805.0, "score": 0.91},
            {"supplier_id": supp_map["ApexScreen Display Works"].id, "name": "ApexScreen Display Works", "quoted_price": 850.0, "score": 0.84},
        ],
        rejected_candidates=[
            {"supplier_id": supp_map["ApexScreen Display Works"].id, "name": "ApexScreen Display Works", "reason": "Higher unit cost (₹850 vs ₹805/₹820) and high MOQ requirement."},
        ],
        rejection_reasons=["Excessive unit cost premium (+₹45/unit)", "Single-source concentration avoidance"],
        constraints={
            "max_lead_time_days": 8,
            "min_supplier_reliability": 0.92,
            "max_single_source_share": 0.70,
        },
        policy_version="v1.4",
        policy_result={
            "rules_checked": 6,
            "violations": 0,
            "requires_human_approval": True,
        },
        optimization_model="MCDA TOPSIS + Simplex LP Multi-Sourcing Split",
        optimization_parameters={"risk_penalty_weight": 0.35, "resilience_split_ratio": [0.70, 0.30]},
        optimization_output={"primary_units": 84000.0, "secondary_units": 36000.0, "supplier_awarded": f"{supp_disp.name} (70%) / VisionTech (30%)"},
        recommendation=f"Execute 70/30 split award: 84,000 units to {supp_disp.name} at ₹820/unit, 36,000 units reserved for VisionTech OLED.",
        expected_financial_impact=68880000.0,
        expected_operational_impact={"summary": "Reduces single-source concentration index from 85% to 62%, eliminating catastrophic shutdown risk."},
        human_approval_requirement=True,
        approver="Chief Supply Chain Officer",
        final_decision="AWARDED",
        execution_result={"status": "SUCCESS", "detail": "PO-2026-DISPLAY-001 transmitted to Lumina; backup SLA activated with VisionTech."},
    )

    dec3 = DecisionLedger(
        decision_id="DEC-2026-00493",
        organization_id=buyer_org.id,
        entity_type="sourcing_award",
        entity_id=comp_camera.id,
        trigger="RFQ-2026-CAMERA-003 Lead-Time vs Freight Optimization",
        input_dataset_references={
            "quotation_matrix": {"version": "v1", "records": 2},
            "supplier_scorecard": {"version": "2026-Q1", "suppliers": ["OptiCore Sensor Labs", "Shenzhen Focal Tech"]},
        },
        data_timestamps={"rfq_close": "2026-09-18T18:00:00Z", "quote_expiry": "2026-10-18T00:00:00Z"},
        data_freshness={"status": "current", "last_verified": "2026-09-18T18:00:00Z"},
        candidate_suppliers=[
            {"supplier_id": supp_cam.id, "name": supp_cam.name, "quoted_price": 605.0, "score": 0.93},
            {"supplier_id": "supp_sz", "name": "Shenzhen Focal Tech", "quoted_price": 590.0, "score": 0.86},
        ],
        rejected_candidates=[
            {"supplier_id": "supp_sz", "name": "Shenzhen Focal Tech", "reason": "14-day sea shipping lead time breaches factory Line Beta 9-day requirement."},
        ],
        rejection_reasons=["Lead time exceeds mandatory 9-day assembly deadline (+5 days)", "Higher customs clearance volatility"],
        constraints={
            "max_lead_time_days": 9,
            "min_supplier_reliability": 0.90,
            "max_acceptable_price": 625.0,
        },
        policy_version="v1.4",
        policy_result={"rules_checked": 6, "violations": 0, "requires_human_approval": False},
        optimization_model="Linear Programming Lead-Time Trade-off Model",
        optimization_parameters={"lead_time_penalty_per_day": 85000.0},
        optimization_output={"primary_allocation_units": 20000.0, "supplier_awarded": supp_cam.name},
        recommendation=f"Award 20,000 units 50MP OIS camera modules to {supp_cam.name} at negotiated rate ₹605/unit with 9-day express dispatch.",
        expected_financial_impact=12100000.0,
        expected_operational_impact={"summary": "Protects Imaging Integration Cell production run without incurring line-stoppage overhead."},
        human_approval_requirement=False,
        approver=users[0].full_name,
        final_decision="AWARDED",
        execution_result={"status": "SUCCESS", "detail": "PO-2026-CAM-003 created with confirmed 9-day express air waybill."},
    )

    dec4 = DecisionLedger(
        decision_id="DEC-2026-00494",
        organization_id=buyer_org.id,
        entity_type="sourcing_award",
        entity_id=comp_battery.id,
        trigger="Volume Commitment Threshold Rebate Evaluation",
        input_dataset_references={
            "contract_master": {"contract_id": "CTR-2026-VOLTIX-BATT", "tier": "Tier-1 Domestic"},
        },
        data_timestamps={"rfq_close": "2026-09-15T12:00:00Z", "quote_expiry": "2026-12-31T00:00:00Z"},
        data_freshness={"status": "current", "last_verified": "2026-09-18T10:00:00Z"},
        candidate_suppliers=[
            {"supplier_id": supp_batt.id, "name": supp_batt.name, "quoted_price": 280.0, "score": 0.95},
        ],
        rejected_candidates=[],
        rejection_reasons=[],
        constraints={"max_lead_time_days": 6, "min_supplier_reliability": 0.93},
        policy_version="v1.4",
        policy_result={"rules_checked": 6, "violations": 0, "requires_human_approval": False},
        optimization_model="EOQ Dynamic Lot Sizing with Tier Rebate",
        optimization_parameters={"volume_rebate_percent": 5.0, "inventory_holding_cost_rate": 0.12},
        optimization_output={"primary_allocation_units": 50000.0, "supplier_awarded": supp_batt.name},
        recommendation=f"Execute 50,000-unit release under blanket contract CTR-2026-VOLTIX-BATT capturing 5.0% volume rebate.",
        expected_financial_impact=14000000.0,
        expected_operational_impact={"summary": "Captures ₹7,00,000 volume rebate while maintaining 14-day safety buffer at Bengaluru plant."},
        human_approval_requirement=False,
        approver=users[0].full_name,
        final_decision="AWARDED",
        execution_result={"status": "SUCCESS", "detail": "PO-2026-BATT-004 generated and sent to Pune dispatch facility."},
    )
    db.add_all([dec1, dec2, dec3, dec4])
    db.commit()

    # 21. Financial Reconciliation Records (4-Way Commercial Match)
    rec1 = FinancialReconciliationRecord(
        reconciliation_id="REC-2026-001",
        organization_id=buyer_org.id,
        purchase_order_id=po2.id,
        shipment_id=shipment2.id,
        quotation_id=q_ram1.id,
        invoice_number="INV-MICRONIX-8819",
        quoted_amount=17600000.0,
        po_amount=17600000.0,
        actual_invoiced_amount=17600000.0,
        unit_price_variance=0.0,
        freight_variance=0.0,
        tax_variance=0.0,
        quantity_variance=0.0,
        net_landed_variance=0.0,
        variance_explanation="Exact 4-way match cleared across quote, PO, shipment receipt, and invoice.",
        status="CLEARED",
        reconciled_at=datetime.now(timezone.utc),
    )

    rec2 = FinancialReconciliationRecord(
        reconciliation_id="REC-2026-002",
        organization_id=buyer_org.id,
        purchase_order_id=po3.id,
        shipment_id=shipment3.id,
        quotation_id=q_cam1.id,
        invoice_number="INV-OPTICORE-4412",
        quoted_amount=12100000.0,
        po_amount=12100000.0,
        actual_invoiced_amount=12112500.0,
        unit_price_variance=0.0,
        freight_variance=12500.0,
        tax_variance=0.0,
        quantity_variance=0.0,
        net_landed_variance=12500.0,
        variance_explanation="Minor freight variance (+₹12,500) due to expedited air freight surcharges; within contractual 0.5% tolerance threshold.",
        status="CLEARED",
        reconciled_at=datetime.now(timezone.utc) - timedelta(hours=4),
    )

    rec3 = FinancialReconciliationRecord(
        reconciliation_id="REC-2026-003",
        organization_id=buyer_org.id,
        purchase_order_id=po4.id,
        shipment_id=shipment4.id,
        invoice_number="INV-VOLTIX-9982",
        quoted_amount=14000000.0,
        po_amount=14000000.0,
        actual_invoiced_amount=14250000.0,
        unit_price_variance=150000.0,
        freight_variance=0.0,
        tax_variance=100000.0,
        quantity_variance=0.0,
        net_landed_variance=250000.0,
        variance_explanation="Flagged price variance: Supplier invoiced ₹285/unit instead of contracted ₹280/unit. ₹2,50,000 payment hold pending credit note issuance.",
        status="FLAGGED",
        reconciled_at=datetime.now(timezone.utc) - timedelta(hours=8),
    )

    rec4 = FinancialReconciliationRecord(
        reconciliation_id="REC-2026-004",
        organization_id=buyer_org.id,
        purchase_order_id=po1.id,
        shipment_id=shipment1.id,
        quotation_id=q1.id,
        invoice_number="INV-LUMINA-1092",
        quoted_amount=68880000.0,
        po_amount=68880000.0,
        actual_invoiced_amount=68880000.0,
        unit_price_variance=0.0,
        freight_variance=0.0,
        tax_variance=0.0,
        quantity_variance=-1230000.0,
        net_landed_variance=-1230000.0,
        variance_explanation="Quantity variance: Vendor invoiced for 84,000 units but factory GRN confirmed receipt of 82,500 units (-1,500 short-shipment). Discrepancy under carrier investigation.",
        status="UNDER_REVIEW",
        reconciled_at=datetime.now(timezone.utc) - timedelta(hours=12),
    )
    db.add_all([rec1, rec2, rec3, rec4])
    db.commit()

    # 22. Disruption Event, Recommendations, Actions & Approval Requests
    evt1 = DisruptionEvent(
        id=str(uuid.uuid4()),
        type="disruption",
        severity="high",
        source="manual",
        location_lat=12.9716,
        location_lng=77.5946,
        radius_km=150.0,
        raw_payload_json={
            "title": "Suwon Logistics Hub Air Cargo Corridor Interruption",
            "affected_component": "16GB LPDDR5X Memory",
            "potential_delay_days": 5,
            "threat": "Typhoon weather alert ground stop on regional freighters",
        },
        data_provenance="synthetic",
        detected_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db.add(evt1)
    db.commit()

    # Recommendation 1: Pending Human Approval
    rec1_id = str(uuid.uuid4())
    rec1 = Recommendation(
        id=rec1_id,
        disruption_event_id=evt1.id,
        action_json={
            "title": "Dual-Source RAM Allocation via Micronix Express Airway",
            "scenario": "SUPPLIER_DISRUPTION",
            "current_strategy_summary": "100% standard air freight from Suwon hub",
            "recommended_strategy_summary": "Reroute 40,000 units via Singapore express air corridor at ₹440/unit",
            "risk_score_delta": -4.2,
            "service_level_delta": 3.8,
            "confidence_score": 0.94,
            "constraints_considered": [
                "Budget threshold ₹1,00,00,000 (Requires Executive Sign-off)",
                "Supplier qualification ISO-9001 verified",
                "Max acceptable lead time 8 days",
            ],
            "policy_evaluation_status": "REQUIRES_APPROVAL",
        },
        score_breakdown_json={"cost": 0.88, "reliability": 0.96, "lead_time": 0.92},
        expected_cost=17600000.0,
        expected_savings=840000.0,
        explanation_text="Reroutes LPDDR5X memory procurement to mitigate Suwon air corridor disruption. Secures delivery deadline within 6 days while generating ₹8,40,000 savings against spot market alternatives.",
        status="pending_review",
        generated_at=datetime.now(timezone.utc) - timedelta(hours=3),
    )

    act1 = Action(
        recommendation_id=rec1_id,
        status="pending",
        approved_by="SYSTEM_AUTO_POLICY",
        timestamp=datetime.now(timezone.utc) - timedelta(hours=3),
        result_json={"requires_human_approval": True, "spend_threshold_exceeded": True},
    )

    appr1 = ApprovalRequest(
        org_id=buyer_org.id,
        purchase_order_id=po2.id,
        recommendation_id=rec1_id,
        title="Dual-Source RAM Allocation via Micronix Express Airway",
        amount=17600000.0,
        risk_level="high",
        triggered_rules=[
            {"rule_id": "POL-SPEND-LIMIT", "rule_name": "Autonomous PO Spend Limit", "threshold": 10000000.0, "actual": 17600000.0}
        ],
        status="pending",
        requested_by=users[0].id,
    )

    # Recommendation 2: Approved
    rec2_id = str(uuid.uuid4())
    rec2 = Recommendation(
        id=rec2_id,
        disruption_event_id=evt1.id,
        action_json={
            "title": "Strategic Display Volume Allocation with Lumina Optronics",
            "scenario": "PRICE_SHOCK",
            "current_strategy_summary": "Spot-market display purchase",
            "recommended_strategy_summary": "Execute 84,000-unit drawdown under master contract CTR-2026-LUMINA-DISP",
            "risk_score_delta": -5.1,
            "service_level_delta": 4.5,
            "confidence_score": 0.97,
            "constraints_considered": [
                "Master supply agreement price lock at ₹820/unit",
                "Factory Line Alpha 4,000 units/day minimum requirement",
            ],
            "policy_evaluation_status": "APPROVED",
        },
        score_breakdown_json={"cost": 0.94, "reliability": 0.98, "lead_time": 0.95},
        expected_cost=68880000.0,
        expected_savings=2520000.0,
        explanation_text="Utilizes contracted volume discount with Lumina Optronics at ₹820/unit, avoiding spot-market inflation and securing 84,000 OLED modules for Line Alpha.",
        status="approved",
        generated_at=datetime.now(timezone.utc) - timedelta(days=1),
    )

    act2 = Action(
        recommendation_id=rec2_id,
        status="approved",
        approved_by="Chief Supply Chain Officer",
        timestamp=datetime.now(timezone.utc) - timedelta(hours=6),
        result_json={"po_generated": "PO-2026-DISPLAY-001", "sap_status": "TRANSMITTED"},
    )

    appr2 = ApprovalRequest(
        org_id=buyer_org.id,
        purchase_order_id=po1.id,
        recommendation_id=rec2_id,
        title="Strategic Display Volume Allocation with Lumina Optronics",
        amount=68880000.0,
        risk_level="medium",
        triggered_rules=[
            {"rule_id": "POL-SINGLE-SOURCE", "rule_name": "Single Sourcing Concentration Ban", "threshold": 0.70, "actual": 0.70}
        ],
        status="approved",
        requested_by=users[0].id,
        reviewed_by=users[0].id,
        reviewed_at=datetime.now(timezone.utc) - timedelta(hours=6),
        comments="Approved under master contract governance with 70% primary cap respected.",
    )

    # Recommendation 3: Rejected
    rec3_id = str(uuid.uuid4())
    rec3 = Recommendation(
        id=rec3_id,
        disruption_event_id=evt1.id,
        action_json={
            "title": "Emergency Dedicated Air Cargo Charter for Camera Sensors",
            "scenario": "SUPPLIER_DISRUPTION",
            "current_strategy_summary": "Standard scheduled cargo flights",
            "recommended_strategy_summary": "Charter dedicated cargo aircraft at 3.5x premium",
            "risk_score_delta": -1.2,
            "service_level_delta": 1.0,
            "confidence_score": 0.62,
            "constraints_considered": [
                "Max expedited freight surcharge: 50% (Exceeded at 250%)",
                "Corporate emergency budget ceiling",
            ],
            "policy_evaluation_status": "REJECTED",
        },
        score_breakdown_json={"cost": 0.40, "reliability": 0.85, "lead_time": 0.99},
        expected_cost=24500000.0,
        expected_savings=-4500000.0,
        explanation_text="Chartering dedicated cargo aircraft exceeds executive freight surcharge limits and yields net negative economic value.",
        status="rejected",
        generated_at=datetime.now(timezone.utc) - timedelta(days=2),
    )

    act3 = Action(
        recommendation_id=rec3_id,
        status="rejected",
        approved_by="Chief Supply Chain Officer",
        timestamp=datetime.now(timezone.utc) - timedelta(hours=14),
        result_json={"rejection_reason": "3.5x freight premium violates emergency transport policy threshold"},
    )

    appr3 = ApprovalRequest(
        org_id=buyer_org.id,
        purchase_order_id=po3.id,
        recommendation_id=rec3_id,
        title="Emergency Dedicated Air Cargo Charter for Camera Sensors",
        amount=24500000.0,
        risk_level="high",
        triggered_rules=[
            {"rule_id": "POL-FREIGHT-SURCHARGE", "rule_name": "Expedited Freight Limit", "threshold": 0.50, "actual": 2.50}
        ],
        status="rejected",
        requested_by=users[0].id,
        reviewed_by=users[0].id,
        reviewed_at=datetime.now(timezone.utc) - timedelta(hours=14),
        comments="Rejected: 3.5x freight premium violates emergency transport policy threshold. Use scheduled express cargo corridor instead.",
    )

    db.add_all([rec1, rec2, rec3, act1, act2, act3, appr1, appr2, appr3])
    db.commit()

    # 23. Execution Batches (DomainEvents tied to approved workflows)
    exec1 = DomainEvent(
        event_id="EVT-EXEC-001",
        event_type="ENTERPRISE_ERP_WMS_EXECUTION",
        aggregate_type="Recommendation",
        aggregate_id=rec2.id,
        org_id=buyer_org.id,
        payload_json={
            "trigger": "Recommendation Approved: Strategic Display Volume Allocation",
            "target_system": "Simulated SAP S/4HANA (BAPI_PO_CREATE1)",
            "operator": "Chief Supply Chain Officer",
            "po_number": po1.po_number,
            "status": "COMPLETED",
        },
        status="published",
        created_at=datetime.now(timezone.utc) - timedelta(hours=5),
    )

    exec2 = DomainEvent(
        event_id="EVT-EXEC-002",
        event_type="ENTERPRISE_ERP_WMS_EXECUTION",
        aggregate_type="Recommendation",
        aggregate_id=rec1.id,
        org_id=buyer_org.id,
        payload_json={
            "trigger": "Recommendation Review: Dual-Source RAM Allocation",
            "target_system": "Simulated SAP Ariba Sourcing Network",
            "operator": "Autonomous Sourcing Agent",
            "rfq_number": "RFQ-2026-RAM-002",
            "status": "COMPLETED",
        },
        status="published",
        created_at=datetime.now(timezone.utc) - timedelta(hours=2),
    )

    exec3 = DomainEvent(
        event_id="EVT-EXEC-003",
        event_type="ENTERPRISE_ERP_WMS_EXECUTION",
        aggregate_type="Recommendation",
        aggregate_id=rec2.id,
        org_id=buyer_org.id,
        payload_json={
            "trigger": "Logistics Dispatch: Inbound ASN Staging & WMS Dock Reservation",
            "target_system": "Simulated Blue Yonder WMS & Manhattan TMS",
            "operator": "Logistics Orchestrator",
            "tracking_number": shipment1.tracking_number,
            "status": "COMPLETED",
        },
        status="published",
        created_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    db.add_all([exec1, exec2, exec3])
    db.commit()

    # 24. AI Governance Agent Runs (Deterministic, truthful agent telemetry)
    run1 = AgentRun(
        org_id=buyer_org.id,
        agent_name="buyer_sourcing_agent",
        task_description="Autonomous Multi-Tier RFQ Sourcing & Constraint-Based Allocation",
        status="completed",
        duration_ms=1840,
        correlation_id="RUN-BSA-20260918-01",
        result_summary="Successfully evaluated 3 supplier quotes against lead-time and unit cost constraints. Recommended optimal dual-sourcing allocation.",
        steps_json=[
            {"tool": "query_supplier_catalog", "status": "authorized", "result": "Retrieved 4 verified catalog entries"},
            {"tool": "evaluate_policy_rules", "status": "authorized", "result": "Policy v1.4 compliance verified: 0 violations"},
            {"tool": "run_mcda_optimization", "status": "authorized", "result": "Allocation solved: 70% primary / 30% secondary"},
        ],
        completed_at=datetime.now(timezone.utc) - timedelta(hours=3),
        created_at=datetime.now(timezone.utc) - timedelta(hours=3, seconds=2),
    )

    run2 = AgentRun(
        org_id=buyer_org.id,
        agent_name="seller_sales_agent",
        task_description="Quotation Generation & Margin Guardrail Evaluation",
        status="completed",
        duration_ms=920,
        correlation_id="RUN-SSA-20260918-02",
        result_summary="Generated dynamic quote for 40,000 units LPDDR5X RAM at ₹440/unit preserving seller private margin floor.",
        steps_json=[
            {"tool": "check_inventory_capacity", "status": "authorized", "result": "Capacity verified: 150,000 units available"},
            {"tool": "check_margin_floor", "status": "authorized", "result": "Quoted price ₹440 > private floor. Guardrail passed."},
        ],
        completed_at=datetime.now(timezone.utc) - timedelta(hours=2),
        created_at=datetime.now(timezone.utc) - timedelta(hours=2, seconds=1),
    )

    run3 = AgentRun(
        org_id=buyer_org.id,
        agent_name="copilot_reasoning_agent",
        task_description="SCM Disruption Blast-Radius & Multi-Tier Graph Analysis",
        status="completed",
        duration_ms=2310,
        correlation_id="RUN-CRA-20260918-03",
        result_summary="Traversed 5-tier supply chain graph from Suwon hub through Line Alpha assembly to customer commitments. Zero policy violations.",
        steps_json=[
            {"tool": "traverse_risk_graph", "status": "authorized", "result": "Identified 2 impacted purchase orders and 1 critical customer order"},
            {"tool": "synthesize_mitigation_plan", "status": "authorized", "result": "Formulated express air-freight bypass strategy"},
        ],
        completed_at=datetime.now(timezone.utc) - timedelta(hours=1),
        created_at=datetime.now(timezone.utc) - timedelta(hours=1, seconds=3),
    )
    db.add_all([run1, run2, run3])
    db.commit()

    print("Enterprise Mobile Manufacturing Full Dataset Seeded Successfully.")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed_enterprise_data(db)
    finally:
        db.close()
