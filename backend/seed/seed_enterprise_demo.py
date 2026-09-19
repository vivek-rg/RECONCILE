"""Deterministic Seed Script for RECONCILE Enterprise Mobile-Hardware Manufacturing.

Seeds:
1. Organizations:
   - Apex Mobile Technologies (Buyer Organization)
   - Micronix Semiconductor (Seller 1 - RAM)
   - Lumina Optronics (Seller 2 - OLED Displays)
   - OptiCore Sensor Labs (Seller 3 - Cameras)
   - Voltix Energy Corp (Battery Supplier)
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
)

from app.auth.security import hash_password

DEMO_PASSWORD_HASH = hash_password("123")


def seed_enterprise_data(db: Session) -> None:
    """Populate enterprise mobile manufacturing dataset deterministically."""
    print("Seeding RECONCILE Enterprise Organizations & Multi-Tenant Data...")

    # 1. Clean existing enterprise records if needed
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
        status="acknowledged",
        approval_status="approved",
    )
    db.add_all([po1, po2])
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
    db.add_all([ctr1, ctr2])
    db.commit()

    # 14. Shipments Attached to PO1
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
    db.add(shipment1)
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
    ]
    db.add_all(orders)
    db.commit()

    # 20. Procurement Decision Ledger Entry (Flagship explainable decision)
    supp_b = supp_map.get("Micronix Semiconductor Ltd.", list(supp_map.values())[0])
    ledger_entry = DecisionLedger(
        decision_id="DEC-2026-00491",
        organization_id=buyer_org.id,
        entity_type="sourcing_award",
        entity_id=comp_ram.id,
        trigger="RFQ-2026-0089 Multi-Source Evaluation & MCDA Optimization",
        input_dataset_references={
            "quotation_matrix": {"version": "v3", "records": 3},
            "supplier_scorecard": {"version": "2026-Q3", "suppliers": ["Micronix", "Lumina", "OptiCore"]},
        },
        data_timestamps={"rfq_close": "2026-09-18T10:00:00Z", "quote_expiry": "2026-10-18T00:00:00Z"},
        data_freshness={"status": "current", "last_verified": "2026-09-18T10:00:00Z"},
        candidate_suppliers=[
            {"supplier_id": supp_b.id, "name": supp_b.name, "quoted_price": 440.0, "score": 0.94},
            {"supplier_id": "supp_c", "name": "SiliconFlow Memory", "quoted_price": 465.0, "score": 0.88},
        ],
        rejected_candidates=[
            {"supplier_id": "supp_c", "name": "SiliconFlow Memory", "reason": "Higher quoted unit cost (+₹25/unit) and lower OTIF reliability (91%)."},
        ],
        rejection_reasons=["Higher quoted unit cost (+₹25/unit)", "Lower historical OTIF reliability (91% vs 97%)"],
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
        recommendation=f"Award 40,000 units of LPDDR5X RAM to {supp_b.name} at ₹440/unit.",
        expected_financial_impact=17600000.0,
        expected_operational_impact={"summary": "100% on-time assembly coverage for Apex Pro 16 production schedule."},
        human_approval_requirement=False,
        approver=users[0].full_name,
        final_decision="AWARDED",
        execution_result={"status": "SUCCESS", "detail": "PO-2026-00491 generated and transmitted via EDI 850."},
    )
    db.add(ledger_entry)
    db.commit()

    # 21. Financial Reconciliation Record (4-Way Commercial Match)
    rec_entry = FinancialReconciliationRecord(
        reconciliation_id="REC-2026-001",
        organization_id=buyer_org.id,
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
    db.add(rec_entry)
    db.commit()

    print("Enterprise Mobile Manufacturing Full Dataset Seeded Successfully.")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed_enterprise_data(db)
    finally:
        db.close()
