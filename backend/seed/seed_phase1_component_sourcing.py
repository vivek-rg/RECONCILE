"""Phase 1 Component Sourcing Seeding Script.

Seeds and enriches the RECONCILE database with:
- All 7 smartphone hardware component categories:
  1. Display (6.7" 120Hz AMOLED Flexible Display)
  2. RAM (LPDDR5X 16GB 8533Mbps DRAM)
  3. Camera (50MP 1/1.3-inch OIS Primary Camera Sensor)
  4. Battery (5000mAh Dual-Cell Silicon-Carbon Battery)
  5. Processor (4nm 5G Ultra Octa-Core Application Processor)
  6. Storage (512GB UFS 4.0 High-Speed Flash Storage)
  7. Sensors (Ultrasonic 3D In-Display Fingerprint Sensor Module)
- 54+ Smartphone hardware suppliers across all 7 categories.
- Synthetic provenance labeling: data_provenance="synthetic"
- Rich commercial terms, volume discount tiers, landed cost parameters, certifications, and audit evidence.
"""

import uuid
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.db.session import SessionLocal, sync_engine
from app.models.enterprise import (
    Organization,
    Component,
    SupplierProfile,
    SupplierCatalogItem,
)


def seed_phase1_sourcing_data():
    db: Session = SessionLocal()
    try:
        # 1. Lookup Buyer Organization
        buyer_org = db.query(Organization).filter(Organization.type == "buyer").first()
        if not buyer_org:
            print("Creating default buyer organization Apex Mobile Technologies...")
            buyer_org = Organization(
                id=str(uuid.uuid4()),
                name="Apex Mobile Technologies Inc.",
                type="buyer",
                industry="Electronics & Mobile Hardware",
                slug="apex-mobile",
                settings_json={"country": "India", "primary_hub": "Chennai Logistics Park & Sriperumbudur Hub"}
            )
            db.add(buyer_org)
            db.commit()
            db.refresh(buyer_org)

        buyer_id = str(buyer_org.id)

        # 2. Ensure all 7 BOM Components exist
        components_def = [
            {
                "name": '6.7" 120Hz AMOLED Flexible Display',
                "category": "Display",
                "sku": "COMP-DISP-OLED-67",
                "target_unit_price": 820.0,
                "monthly_demand": 100000.0,
                "criticality": "critical",
                "safety_stock_units": 15000.0,
                "reorder_point_units": 25000.0,
                "target_lead_time_days": 7,
                "max_acceptable_price": 950.0,
                "max_acceptable_lead_time": 14,
                "specifications": {
                    "panel_type": "Flexible AMOLED LTPO",
                    "resolution": "3200 x 1440 (QHD+)",
                    "refresh_rate": "1-120Hz Adaptive",
                    "peak_brightness": "2600 nits",
                    "color_gamut": "100% DCI-P3",
                    "pwm_dimming": "2160Hz High-Frequency",
                    "cover_glass": "Corning Gorilla Glass Victus 2",
                    "interface": "MIPI DSI-2 4-lane",
                }
            },
            {
                "name": "LPDDR5X 16GB 8533Mbps DRAM",
                "category": "RAM",
                "sku": "COMP-RAM-LPDDR5X-16G",
                "target_unit_price": 450.0,
                "monthly_demand": 100000.0,
                "criticality": "high",
                "safety_stock_units": 12000.0,
                "reorder_point_units": 20000.0,
                "target_lead_time_days": 7,
                "max_acceptable_price": 520.0,
                "max_acceptable_lead_time": 12,
                "specifications": {
                    "density": "16GB (128Gb)",
                    "data_rate": "8533 Mbps",
                    "voltage": "1.05V / 0.9V VDD2/VDDQ",
                    "package": "315-ball FBGA PoP",
                    "operating_temp": "-25°C to +85°C",
                    "burst_length": "BL16 / BL32",
                    "die_process": "1-beta nm EUV",
                }
            },
            {
                "name": "50MP 1/1.3-inch OIS Primary Camera Sensor",
                "category": "Camera",
                "sku": "COMP-CAM-50MP-OIS",
                "target_unit_price": 620.0,
                "monthly_demand": 100000.0,
                "criticality": "high",
                "safety_stock_units": 10000.0,
                "reorder_point_units": 18000.0,
                "target_lead_time_days": 9,
                "max_acceptable_price": 720.0,
                "max_acceptable_lead_time": 16,
                "specifications": {
                    "effective_resolution": "50.3 MP (8192 x 6144)",
                    "sensor_size": "1/1.31-inch optical format",
                    "pixel_size": "1.2μm (2.4μm Quad-Bayer binning)",
                    "focus_system": "All-pixel Dual PD Auto-Focus",
                    "stabilization": "SMA Dual-Axis Optical Image Stabilization",
                    "video_modes": "8K@30fps, 4K@120fps Dolby Vision HDR",
                    "shutter_type": "Electronic Rolling Shutter",
                }
            },
            {
                "name": "5000mAh Dual-Cell Silicon-Carbon Battery",
                "category": "Battery",
                "sku": "COMP-BAT-5000MAH-SIC",
                "target_unit_price": 280.0,
                "monthly_demand": 100000.0,
                "criticality": "critical",
                "safety_stock_units": 15000.0,
                "reorder_point_units": 25000.0,
                "target_lead_time_days": 6,
                "max_acceptable_price": 320.0,
                "max_acceptable_lead_time": 10,
                "specifications": {
                    "nominal_capacity": "5000 mAh (19.45 Wh)",
                    "cell_chemistry": "Silicon-Carbon Anode + High-Ni Cathode",
                    "energy_density": "780 Wh/L",
                    "charge_rating": "100W SuperVOOC / USB-PD 3.0 (0-100% in 22 min)",
                    "cycle_life": "1600 cycles to ≥80% retention",
                    "safety_protection": "Dual PCM with HW OTP/OCP/UVP & thermal cutoff",
                    "form_factor": "Dual-cell L-shaped pouch",
                }
            },
            {
                "name": "4nm 5G Ultra Octa-Core Application Processor",
                "category": "Processor",
                "sku": "COMP-CPU-4NM-OCTA",
                "target_unit_price": 1450.0,
                "monthly_demand": 100000.0,
                "criticality": "critical",
                "safety_stock_units": 8000.0,
                "reorder_point_units": 15000.0,
                "target_lead_time_days": 10,
                "max_acceptable_price": 1650.0,
                "max_acceptable_lead_time": 18,
                "specifications": {
                    "process_node": "TSMC 4nm (N4P) FinFET",
                    "cpu_architecture": "1x Cortex-X4 (3.3GHz) + 5x Cortex-A720 (3.0GHz) + 2x Cortex-A520 (2.2GHz)",
                    "gpu": "Adreno / Immortalis Ray-Tracing Hardware GPU",
                    "npu": "45 TOPS Generative AI Engine",
                    "modem": "Integrated 3GPP Rel-17 5G Sub-6GHz + mmWave (10 Gbps DL)",
                    "isp": "Cognitive Triple 18-bit Spectra ISP",
                    "memory_support": "LPDDR5X 8533Mbps & UFS 4.0",
                }
            },
            {
                "name": "512GB UFS 4.0 High-Speed Flash Storage",
                "category": "Storage",
                "sku": "COMP-STO-512G-UFS4",
                "target_unit_price": 340.0,
                "monthly_demand": 100000.0,
                "criticality": "high",
                "safety_stock_units": 10000.0,
                "reorder_point_units": 18000.0,
                "target_lead_time_days": 7,
                "max_acceptable_price": 400.0,
                "max_acceptable_lead_time": 14,
                "specifications": {
                    "density": "512 GB",
                    "interface_standard": "JEDEC UFS 4.0 (Gear 5 2-lane)",
                    "sequential_read": "Up to 4200 MB/s",
                    "sequential_write": "Up to 3400 MB/s",
                    "random_read_iops": "400,000 IOPS",
                    "random_write_iops": "540,000 IOPS",
                    "nand_architecture": "232-Layer 3D TLC BiCS/V-NAND",
                    "supply_voltage": "VCC 2.5V, VCCQ 1.2V",
                }
            },
            {
                "name": "Ultrasonic 3D In-Display Fingerprint Sensor Module",
                "category": "Sensors",
                "sku": "COMP-SEN-FP-ULTRA3D",
                "target_unit_price": 115.0,
                "monthly_demand": 100000.0,
                "criticality": "medium",
                "safety_stock_units": 14000.0,
                "reorder_point_units": 22000.0,
                "target_lead_time_days": 6,
                "max_acceptable_price": 145.0,
                "max_acceptable_lead_time": 12,
                "specifications": {
                    "sensing_technology": "Piezoelectric Ultrasonic Transducer 3D Matrix",
                    "active_area": "20mm x 30mm (Large surface scanning)",
                    "sub_surface_penetration": "Scans dermal ridges through wet/oily glass",
                    "verification_speed": "< 180 ms latency",
                    "anti_spoofing": "Liveness biometric pulse detection & anti-spoof AI",
                    "thickness": "0.15 mm ultra-thin flex substrate",
                    "interface": "SPI / I2C at 1.8V",
                }
            },
        ]

        component_map = {}
        for cdef in components_def:
            comp = db.query(Component).filter(Component.category == cdef["category"]).first()
            if not comp:
                comp = Component(
                    id=str(uuid.uuid4()),
                    organization_id=buyer_id,
                    name=cdef["name"],
                    category=cdef["category"],
                    sku=cdef["sku"],
                    unit_of_measure="units",
                    target_unit_price=cdef["target_unit_price"],
                    monthly_demand=cdef["monthly_demand"],
                    criticality=cdef["criticality"],
                    safety_stock_units=cdef["safety_stock_units"],
                    reorder_point_units=cdef["reorder_point_units"],
                    target_lead_time_days=cdef["target_lead_time_days"],
                    max_acceptable_price=cdef["max_acceptable_price"],
                    max_acceptable_lead_time=cdef["max_acceptable_lead_time"],
                    specifications_json=cdef["specifications"],
                )
                db.add(comp)
                db.commit()
                db.refresh(comp)
                print(f"Created Component: {comp.name}")
            else:
                # Update specs if missing
                comp.name = cdef["name"]
                comp.sku = cdef["sku"]
                comp.target_unit_price = cdef["target_unit_price"]
                comp.specifications_json = cdef["specifications"]
                db.commit()
            component_map[cdef["category"]] = comp

        # 3. Comprehensive Master Supplier Registry (54 Suppliers across all 7 categories)
        suppliers_master = [
            # ---------------- DISPLAY SUPPLIERS (8) ----------------
            {
                "category": "Display",
                "name": "Lumina Optronics Co.",
                "location": "Suwon, South Korea / Bengaluru Hub",
                "country": "South Korea",
                "city": "Suwon",
                "lat": 37.2636, "lng": 127.0286,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 96.5, "otif_rate_percent": 97.8, "defect_rate_ppm": 95.0, "financial_stability": 94.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "REACH", "Sony Green Partner"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 96, "last_audit": "2026-03-15", "esg_rating": "A+"},
                "product": {
                    "model_number": "LUM-OLED-67-LTPO4", "manufacturer_name": "Lumina Optronics Co.",
                    "unit_price": 820.0, "lead_time_days": 7, "min_order_qty": 1000.0, "monthly_capacity": 450000.0,
                    "logistics_cost": 15.0, "packaging_cost": 5.0, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "DDP", "stock_on_hand": 85000.0,
                    "volume_tiers": [
                        {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 820.0},
                        {"min_quantity": 10000, "max_quantity": 49999, "unit_price": 795.0},
                        {"min_quantity": 50000, "max_quantity": None, "unit_price": 770.0},
                    ]
                }
            },
            {
                "category": "Display",
                "name": "VisionTech OLED Solutions",
                "location": "Shenzhen, China / Chennai Logistics Park",
                "country": "China",
                "city": "Shenzhen",
                "lat": 22.5431, "lng": 114.0579,
                "tier": "Tier-1",
                "reliability_score": 0.94, "quality_rating": 93.8, "otif_rate_percent": 94.2, "defect_rate_ppm": 140.0, "financial_stability": 91.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS", "QC 080000"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 92, "last_audit": "2026-01-20", "esg_rating": "A"},
                "product": {
                    "model_number": "VT-67-AMOFLEX-V2", "manufacturer_name": "VisionTech OLED Solutions",
                    "unit_price": 805.0, "lead_time_days": 9, "min_order_qty": 2000.0, "monthly_capacity": 600000.0,
                    "logistics_cost": 14.0, "packaging_cost": 4.5, "insurance_rate": 0.5, "warranty_months": 12, "delivery_terms": "CIF", "stock_on_hand": 120000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 805.0},
                        {"min_quantity": 20000, "max_quantity": 79999, "unit_price": 780.0},
                        {"min_quantity": 80000, "max_quantity": None, "unit_price": 755.0},
                    ]
                }
            },
            {
                "category": "Display",
                "name": "ApexScreen Display Works",
                "location": "Hsinchu Science Park, Taiwan",
                "country": "Taiwan",
                "city": "Hsinchu",
                "lat": 24.7820, "lng": 120.9980,
                "tier": "Tier-1",
                "reliability_score": 0.97, "quality_rating": 97.2, "otif_rate_percent": 98.4, "defect_rate_ppm": 70.0, "financial_stability": 96.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 98, "last_audit": "2026-04-10", "esg_rating": "AA"},
                "product": {
                    "model_number": "AS-OLED-FLEX-670", "manufacturer_name": "ApexScreen Display Works",
                    "unit_price": 850.0, "lead_time_days": 6, "min_order_qty": 1000.0, "monthly_capacity": 380000.0,
                    "logistics_cost": 16.0, "packaging_cost": 6.0, "insurance_rate": 0.45, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 65000.0,
                    "volume_tiers": [
                        {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 850.0},
                        {"min_quantity": 10000, "max_quantity": 49999, "unit_price": 820.0},
                        {"min_quantity": 50000, "max_quantity": None, "unit_price": 795.0},
                    ]
                }
            },
            {
                "category": "Display",
                "name": "BOE Optoelectronics Technology",
                "location": "Chengdu B7 Fab, Sichuan, China",
                "country": "China",
                "city": "Chengdu",
                "lat": 30.6586, "lng": 104.0648,
                "tier": "Tier-1",
                "reliability_score": 0.95, "quality_rating": 95.0, "otif_rate_percent": 96.0, "defect_rate_ppm": 110.0, "financial_stability": 95.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 94, "last_audit": "2026-02-18", "esg_rating": "A"},
                "product": {
                    "model_number": "BOE-Q9-FLEX-67", "manufacturer_name": "BOE Technology Group",
                    "unit_price": 790.0, "lead_time_days": 8, "min_order_qty": 5000.0, "monthly_capacity": 1200000.0,
                    "logistics_cost": 13.5, "packaging_cost": 4.0, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "DDP", "stock_on_hand": 210000.0,
                    "volume_tiers": [
                        {"min_quantity": 5000, "max_quantity": 24999, "unit_price": 790.0},
                        {"min_quantity": 25000, "max_quantity": 99999, "unit_price": 760.0},
                        {"min_quantity": 100000, "max_quantity": None, "unit_price": 735.0},
                    ]
                }
            },
            {
                "category": "Display",
                "name": "LG Display Co., Ltd.",
                "location": "Paju E6 Complex, South Korea",
                "country": "South Korea",
                "city": "Paju",
                "lat": 37.7599, "lng": 126.7800,
                "tier": "Tier-1",
                "reliability_score": 0.98, "quality_rating": 98.0, "otif_rate_percent": 99.1, "defect_rate_ppm": 55.0, "financial_stability": 97.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "UL Verified"],
                "audit_evidence": {"auditor": "TÜV Rheinland", "audit_score": 99, "last_audit": "2026-05-02", "esg_rating": "AAA"},
                "product": {
                    "model_number": "LGD-POLED-M12-67", "manufacturer_name": "LG Display",
                    "unit_price": 870.0, "lead_time_days": 5, "min_order_qty": 2000.0, "monthly_capacity": 550000.0,
                    "logistics_cost": 17.0, "packaging_cost": 6.5, "insurance_rate": 0.4, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 95000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 14999, "unit_price": 870.0},
                        {"min_quantity": 15000, "max_quantity": 59999, "unit_price": 835.0},
                        {"min_quantity": 60000, "max_quantity": None, "unit_price": 810.0},
                    ]
                }
            },
            {
                "category": "Display",
                "name": "Tianma Microelectronics Co.",
                "location": "Wuhan G6 LTPS Fab, Hubei, China",
                "country": "China",
                "city": "Wuhan",
                "lat": 30.5928, "lng": 114.3055,
                "tier": "Tier-2",
                "reliability_score": 0.91, "quality_rating": 91.5, "otif_rate_percent": 92.5, "defect_rate_ppm": 210.0, "financial_stability": 87.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 88, "last_audit": "2025-11-12", "esg_rating": "BBB"},
                "product": {
                    "model_number": "TM-AMOLED-67-FHD", "manufacturer_name": "Tianma Microelectronics",
                    "unit_price": 765.0, "lead_time_days": 11, "min_order_qty": 5000.0, "monthly_capacity": 300000.0,
                    "logistics_cost": 15.0, "packaging_cost": 4.0, "insurance_rate": 0.6, "warranty_months": 12, "delivery_terms": "FOB", "stock_on_hand": 45000.0,
                    "volume_tiers": [
                        {"min_quantity": 5000, "max_quantity": 29999, "unit_price": 765.0},
                        {"min_quantity": 30000, "max_quantity": None, "unit_price": 740.0},
                    ]
                }
            },
            {
                "category": "Display",
                "name": "CSOT Optoelectronics (TCL)",
                "location": "Shenzhen T4 G6 Fab, Guangdong, China",
                "country": "China",
                "city": "Shenzhen",
                "lat": 22.6860, "lng": 113.8820,
                "tier": "Tier-1",
                "reliability_score": 0.93, "quality_rating": 93.0, "otif_rate_percent": 94.0, "defect_rate_ppm": 160.0, "financial_stability": 92.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 91, "last_audit": "2026-01-08", "esg_rating": "A"},
                "product": {
                    "model_number": "CSOT-C8-LTPO-67", "manufacturer_name": "TCL CSOT",
                    "unit_price": 815.0, "lead_time_days": 9, "min_order_qty": 3000.0, "monthly_capacity": 700000.0,
                    "logistics_cost": 14.5, "packaging_cost": 5.0, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "CIF", "stock_on_hand": 110000.0,
                    "volume_tiers": [
                        {"min_quantity": 3000, "max_quantity": 19999, "unit_price": 815.0},
                        {"min_quantity": 20000, "max_quantity": None, "unit_price": 785.0},
                    ]
                }
            },
            {
                "category": "Display",
                "name": "DeltaPanel Tech (Facility Overhaul)",
                "location": "Taoyuan, Taiwan",
                "country": "Taiwan",
                "city": "Taoyuan",
                "lat": 24.9936, "lng": 121.3010,
                "tier": "Tier-2",
                "reliability_score": 0.78, "quality_rating": 82.0, "otif_rate_percent": 81.0, "defect_rate_ppm": 480.0, "financial_stability": 74.0, "is_preferred": False, "status": "inactive",
                "certifications": ["ISO 9001"],
                "audit_evidence": {"auditor": "Intertek", "audit_score": 76, "last_audit": "2025-08-10", "esg_rating": "CCC"},
                "product": {
                    "model_number": "DP-67-AMO-OBS", "manufacturer_name": "DeltaPanel Tech",
                    "unit_price": 720.0, "lead_time_days": 25, "min_order_qty": 10000.0, "monthly_capacity": 150000.0,
                    "logistics_cost": 22.0, "packaging_cost": 5.0, "insurance_rate": 0.8, "warranty_months": 6, "delivery_terms": "EXW", "stock_on_hand": 5000.0,
                    "volume_tiers": [{"min_quantity": 10000, "max_quantity": None, "unit_price": 720.0}]
                }
            },

            # ---------------- RAM SUPPLIERS (8) ----------------
            {
                "category": "RAM",
                "name": "Micronix Semiconductor Ltd.",
                "location": "Taichung / Noida Electronic City Hub",
                "country": "Taiwan",
                "city": "Taichung",
                "lat": 24.1477, "lng": 120.6736,
                "tier": "Tier-1",
                "reliability_score": 0.97, "quality_rating": 96.0, "otif_rate_percent": 97.5, "defect_rate_ppm": 80.0, "financial_stability": 95.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "JEDEC Member"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 97, "last_audit": "2026-03-22", "esg_rating": "AA"},
                "product": {
                    "model_number": "MX-LPDDR5X-16G-85", "manufacturer_name": "Micronix Semiconductor",
                    "unit_price": 450.0, "lead_time_days": 7, "min_order_qty": 1000.0, "monthly_capacity": 500000.0,
                    "logistics_cost": 10.0, "packaging_cost": 3.5, "insurance_rate": 0.45, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 140000.0,
                    "volume_tiers": [
                        {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 450.0},
                        {"min_quantity": 10000, "max_quantity": 49999, "unit_price": 435.0},
                        {"min_quantity": 50000, "max_quantity": None, "unit_price": 418.0},
                    ]
                }
            },
            {
                "category": "RAM",
                "name": "Hynix Dynamics Corp",
                "location": "Icheon Campus, South Korea",
                "country": "South Korea",
                "city": "Icheon",
                "lat": 37.2723, "lng": 127.4350,
                "tier": "Tier-1",
                "reliability_score": 0.95, "quality_rating": 95.2, "otif_rate_percent": 96.0, "defect_rate_ppm": 105.0, "financial_stability": 94.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 94, "last_audit": "2026-02-14", "esg_rating": "A+"},
                "product": {
                    "model_number": "HD-5X-16GB-8533", "manufacturer_name": "Hynix Dynamics Corp",
                    "unit_price": 442.0, "lead_time_days": 8, "min_order_qty": 2000.0, "monthly_capacity": 650000.0,
                    "logistics_cost": 11.5, "packaging_cost": 3.0, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "DDP", "stock_on_hand": 160000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 442.0},
                        {"min_quantity": 20000, "max_quantity": 69999, "unit_price": 425.0},
                        {"min_quantity": 70000, "max_quantity": None, "unit_price": 410.0},
                    ]
                }
            },
            {
                "category": "RAM",
                "name": "Samsung Electronics Semiconductor DRAM",
                "location": "Hwaseong Nano City, Gyeonggi-do, South Korea",
                "country": "South Korea",
                "city": "Hwaseong",
                "lat": 37.2086, "lng": 127.0519,
                "tier": "Tier-1",
                "reliability_score": 0.98, "quality_rating": 98.5, "otif_rate_percent": 99.0, "defect_rate_ppm": 45.0, "financial_stability": 98.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "REACH", "Sony Green Partner"],
                "audit_evidence": {"auditor": "TÜV Rheinland", "audit_score": 99, "last_audit": "2026-04-18", "esg_rating": "AAA"},
                "product": {
                    "model_number": "SEC-K3KL9-16G-LPDDR5X", "manufacturer_name": "Samsung Electronics",
                    "unit_price": 465.0, "lead_time_days": 5, "min_order_qty": 2000.0, "monthly_capacity": 900000.0,
                    "logistics_cost": 12.0, "packaging_cost": 4.0, "insurance_rate": 0.4, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 220000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 14999, "unit_price": 465.0},
                        {"min_quantity": 15000, "max_quantity": 59999, "unit_price": 440.0},
                        {"min_quantity": 60000, "max_quantity": None, "unit_price": 422.0},
                    ]
                }
            },
            {
                "category": "RAM",
                "name": "Nanya Technology Corp.",
                "location": "New Taipei City Fab 3A, Taiwan",
                "country": "Taiwan",
                "city": "New Taipei",
                "lat": 25.0425, "lng": 121.4650,
                "tier": "Tier-2",
                "reliability_score": 0.92, "quality_rating": 92.0, "otif_rate_percent": 93.5, "defect_rate_ppm": 170.0, "financial_stability": 89.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 90, "last_audit": "2026-01-14", "esg_rating": "A"},
                "product": {
                    "model_number": "NT-DRAM-16G-5X", "manufacturer_name": "Nanya Technology",
                    "unit_price": 430.0, "lead_time_days": 10, "min_order_qty": 3000.0, "monthly_capacity": 280000.0,
                    "logistics_cost": 11.0, "packaging_cost": 3.0, "insurance_rate": 0.5, "warranty_months": 12, "delivery_terms": "CIF", "stock_on_hand": 75000.0,
                    "volume_tiers": [
                        {"min_quantity": 3000, "max_quantity": 19999, "unit_price": 430.0},
                        {"min_quantity": 20000, "max_quantity": None, "unit_price": 412.0},
                    ]
                }
            },
            {
                "category": "RAM",
                "name": "CXMT (ChangXin Memory Technologies)",
                "location": "Hefei Fab 1, Anhui, China",
                "country": "China",
                "city": "Hefei",
                "lat": 31.8612, "lng": 117.2847,
                "tier": "Tier-2",
                "reliability_score": 0.89, "quality_rating": 90.5, "otif_rate_percent": 91.0, "defect_rate_ppm": 240.0, "financial_stability": 91.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "CEPREI", "audit_score": 87, "last_audit": "2025-12-05", "esg_rating": "BBB"},
                "product": {
                    "model_number": "CX-LP5X-16GB-85", "manufacturer_name": "CXMT",
                    "unit_price": 415.0, "lead_time_days": 12, "min_order_qty": 5000.0, "monthly_capacity": 420000.0,
                    "logistics_cost": 13.0, "packaging_cost": 3.0, "insurance_rate": 0.55, "warranty_months": 12, "delivery_terms": "DDP", "stock_on_hand": 90000.0,
                    "volume_tiers": [
                        {"min_quantity": 5000, "max_quantity": 24999, "unit_price": 415.0},
                        {"min_quantity": 25000, "max_quantity": None, "unit_price": 395.0},
                    ]
                }
            },
            {
                "category": "RAM",
                "name": "Winbond Electronics Corp.",
                "location": "Central Taiwan Science Park, Taichung",
                "country": "Taiwan",
                "city": "Taichung",
                "lat": 24.2185, "lng": 120.6120,
                "tier": "Tier-2",
                "reliability_score": 0.93, "quality_rating": 93.0, "otif_rate_percent": 94.5, "defect_rate_ppm": 150.0, "financial_stability": 90.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 91, "last_audit": "2026-02-28", "esg_rating": "A"},
                "product": {
                    "model_number": "WB-LPDDR5X-16G", "manufacturer_name": "Winbond Electronics",
                    "unit_price": 438.0, "lead_time_days": 9, "min_order_qty": 2500.0, "monthly_capacity": 250000.0,
                    "logistics_cost": 10.5, "packaging_cost": 3.0, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "CIF", "stock_on_hand": 60000.0,
                    "volume_tiers": [
                        {"min_quantity": 2500, "max_quantity": 19999, "unit_price": 438.0},
                        {"min_quantity": 20000, "max_quantity": None, "unit_price": 420.0},
                    ]
                }
            },
            {
                "category": "RAM",
                "name": "Elite Semiconductor Microelectronics (ESMT)",
                "location": "Hsinchu Science Park, Taiwan",
                "country": "Taiwan",
                "city": "Hsinchu",
                "lat": 24.7730, "lng": 121.0110,
                "tier": "Tier-2",
                "reliability_score": 0.90, "quality_rating": 91.0, "otif_rate_percent": 92.0, "defect_rate_ppm": 190.0, "financial_stability": 88.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 89, "last_audit": "2026-01-25", "esg_rating": "BBB"},
                "product": {
                    "model_number": "ESMT-LP5X-16G", "manufacturer_name": "ESMT",
                    "unit_price": 425.0, "lead_time_days": 11, "min_order_qty": 4000.0, "monthly_capacity": 210000.0,
                    "logistics_cost": 11.0, "packaging_cost": 3.0, "insurance_rate": 0.5, "warranty_months": 12, "delivery_terms": "FOB", "stock_on_hand": 50000.0,
                    "volume_tiers": [{"min_quantity": 4000, "max_quantity": None, "unit_price": 425.0}]
                }
            },
            {
                "category": "RAM",
                "name": "SiliconNexus Components (Halt Notice)",
                "location": "Shenzhen, China",
                "country": "China",
                "city": "Shenzhen",
                "lat": 22.5320, "lng": 113.9310,
                "tier": "Tier-2",
                "reliability_score": 0.74, "quality_rating": 80.0, "otif_rate_percent": 79.0, "defect_rate_ppm": 520.0, "financial_stability": 71.0, "is_preferred": False, "status": "inactive",
                "certifications": ["ISO 9001"],
                "audit_evidence": {"auditor": "Intertek", "audit_score": 73, "last_audit": "2025-07-15", "esg_rating": "CCC"},
                "product": {
                    "model_number": "SN-RAM-16G-ERR", "manufacturer_name": "SiliconNexus",
                    "unit_price": 390.0, "lead_time_days": 28, "min_order_qty": 10000.0, "monthly_capacity": 80000.0,
                    "logistics_cost": 18.0, "packaging_cost": 3.0, "insurance_rate": 0.8, "warranty_months": 6, "delivery_terms": "EXW", "stock_on_hand": 2000.0,
                    "volume_tiers": [{"min_quantity": 10000, "max_quantity": None, "unit_price": 390.0}]
                }
            },

            # ---------------- CAMERA SUPPLIERS (8) ----------------
            {
                "category": "Camera",
                "name": "OptiCore Sensor Labs",
                "location": "Yokohama, Japan / Bengaluru Tech Park",
                "country": "Japan",
                "city": "Yokohama",
                "lat": 35.4437, "lng": 139.6380,
                "tier": "Tier-1",
                "reliability_score": 0.98, "quality_rating": 98.0, "otif_rate_percent": 98.8, "defect_rate_ppm": 50.0, "financial_stability": 96.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "REACH", "Sony Green Partner"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 98, "last_audit": "2026-03-30", "esg_rating": "AAA"},
                "product": {
                    "model_number": "OC-50MP-OIS-PRO", "manufacturer_name": "OptiCore Sensor Labs",
                    "unit_price": 620.0, "lead_time_days": 8, "min_order_qty": 1000.0, "monthly_capacity": 320000.0,
                    "logistics_cost": 16.0, "packaging_cost": 8.0, "insurance_rate": 0.6, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 70000.0,
                    "volume_tiers": [
                        {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 620.0},
                        {"min_quantity": 10000, "max_quantity": 39999, "unit_price": 595.0},
                        {"min_quantity": 40000, "max_quantity": None, "unit_price": 575.0},
                    ]
                }
            },
            {
                "category": "Camera",
                "name": "Sony Semiconductor Solutions Corp.",
                "location": "Atsugi Technology Center, Kanagawa, Japan",
                "country": "Japan",
                "city": "Atsugi",
                "lat": 35.4430, "lng": 139.3620,
                "tier": "Tier-1",
                "reliability_score": 0.99, "quality_rating": 99.2, "otif_rate_percent": 99.5, "defect_rate_ppm": 35.0, "financial_stability": 98.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 99, "last_audit": "2026-04-25", "esg_rating": "AAA"},
                "product": {
                    "model_number": "LYTIA-LYT-808-50MP", "manufacturer_name": "Sony Semiconductor Solutions",
                    "unit_price": 660.0, "lead_time_days": 6, "min_order_qty": 1500.0, "monthly_capacity": 650000.0,
                    "logistics_cost": 17.5, "packaging_cost": 9.0, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 130000.0,
                    "volume_tiers": [
                        {"min_quantity": 1500, "max_quantity": 14999, "unit_price": 660.0},
                        {"min_quantity": 15000, "max_quantity": 59999, "unit_price": 630.0},
                        {"min_quantity": 60000, "max_quantity": None, "unit_price": 605.0},
                    ]
                }
            },
            {
                "category": "Camera",
                "name": "Samsung ISOCELL Imaging Division",
                "location": "Giheung Campus, Gyeonggi-do, South Korea",
                "country": "South Korea",
                "city": "Giheung",
                "lat": 37.2285, "lng": 127.1060,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 96.5, "otif_rate_percent": 97.2, "defect_rate_ppm": 75.0, "financial_stability": 97.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "TÜV Rheinland", "audit_score": 96, "last_audit": "2026-03-05", "esg_rating": "AA"},
                "product": {
                    "model_number": "ISOCELL-GNJ-50MP-13", "manufacturer_name": "Samsung Electronics",
                    "unit_price": 610.0, "lead_time_days": 7, "min_order_qty": 2000.0, "monthly_capacity": 550000.0,
                    "logistics_cost": 15.0, "packaging_cost": 7.5, "insurance_rate": 0.55, "warranty_months": 18, "delivery_terms": "DDP", "stock_on_hand": 115000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 610.0},
                        {"min_quantity": 20000, "max_quantity": 69999, "unit_price": 585.0},
                        {"min_quantity": 70000, "max_quantity": None, "unit_price": 560.0},
                    ]
                }
            },
            {
                "category": "Camera",
                "name": "OmniVision Technologies Inc.",
                "location": "Santa Clara, CA / Shanghai R&D Center",
                "country": "United States",
                "city": "Santa Clara",
                "lat": 37.3541, "lng": -121.9552,
                "tier": "Tier-1",
                "reliability_score": 0.94, "quality_rating": 94.0, "otif_rate_percent": 95.0, "defect_rate_ppm": 120.0, "financial_stability": 93.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 93, "last_audit": "2026-02-12", "esg_rating": "A"},
                "product": {
                    "model_number": "OV50H-13-OIS", "manufacturer_name": "OmniVision Technologies",
                    "unit_price": 585.0, "lead_time_days": 9, "min_order_qty": 2500.0, "monthly_capacity": 700000.0,
                    "logistics_cost": 16.5, "packaging_cost": 7.0, "insurance_rate": 0.55, "warranty_months": 18, "delivery_terms": "CIF", "stock_on_hand": 140000.0,
                    "volume_tiers": [
                        {"min_quantity": 2500, "max_quantity": 19999, "unit_price": 585.0},
                        {"min_quantity": 20000, "max_quantity": None, "unit_price": 560.0},
                    ]
                }
            },
            {
                "category": "Camera",
                "name": "Sunny Optical Technology",
                "location": "Yuyao, Zhejiang, China",
                "country": "China",
                "city": "Yuyao",
                "lat": 30.0435, "lng": 121.1560,
                "tier": "Tier-1",
                "reliability_score": 0.93, "quality_rating": 93.2, "otif_rate_percent": 94.0, "defect_rate_ppm": 135.0, "financial_stability": 91.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "IATF 16949", "RoHS"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 91, "last_audit": "2026-01-18", "esg_rating": "A"},
                "product": {
                    "model_number": "SUNNY-CAM-50M-OIS", "manufacturer_name": "Sunny Optical",
                    "unit_price": 575.0, "lead_time_days": 10, "min_order_qty": 3000.0, "monthly_capacity": 850000.0,
                    "logistics_cost": 14.0, "packaging_cost": 6.5, "insurance_rate": 0.5, "warranty_months": 12, "delivery_terms": "DDP", "stock_on_hand": 180000.0,
                    "volume_tiers": [
                        {"min_quantity": 3000, "max_quantity": 29999, "unit_price": 575.0},
                        {"min_quantity": 30000, "max_quantity": None, "unit_price": 550.0},
                    ]
                }
            },
            {
                "category": "Camera",
                "name": "STMicroelectronics Imaging Div.",
                "location": "Grenoble Technology Park, France",
                "country": "France",
                "city": "Grenoble",
                "lat": 45.1885, "lng": 5.7245,
                "tier": "Tier-1",
                "reliability_score": 0.95, "quality_rating": 95.8, "otif_rate_percent": 96.5, "defect_rate_ppm": 85.0, "financial_stability": 95.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "AFNOR", "audit_score": 95, "last_audit": "2026-03-12", "esg_rating": "AA"},
                "product": {
                    "model_number": "STM-VD56G3-50M", "manufacturer_name": "STMicroelectronics",
                    "unit_price": 635.0, "lead_time_days": 8, "min_order_qty": 1500.0, "monthly_capacity": 280000.0,
                    "logistics_cost": 18.0, "packaging_cost": 8.0, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 55000.0,
                    "volume_tiers": [
                        {"min_quantity": 1500, "max_quantity": 19999, "unit_price": 635.0},
                        {"min_quantity": 20000, "max_quantity": None, "unit_price": 610.0},
                    ]
                }
            },
            {
                "category": "Camera",
                "name": "Largan Precision Co., Ltd.",
                "location": "Taichung Precision Machinery Park, Taiwan",
                "country": "Taiwan",
                "city": "Taichung",
                "lat": 24.1610, "lng": 120.5920,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 97.0, "otif_rate_percent": 97.8, "defect_rate_ppm": 65.0, "financial_stability": 96.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 97, "last_audit": "2026-04-02", "esg_rating": "AA"},
                "product": {
                    "model_number": "LARGAN-7P-50MP-OIS", "manufacturer_name": "Largan Precision",
                    "unit_price": 645.0, "lead_time_days": 7, "min_order_qty": 2000.0, "monthly_capacity": 420000.0,
                    "logistics_cost": 15.5, "packaging_cost": 7.5, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 85000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 14999, "unit_price": 645.0},
                        {"min_quantity": 15000, "max_quantity": None, "unit_price": 620.0},
                    ]
                }
            },
            {
                "category": "Camera",
                "name": "AAC Technologies Optics Unit",
                "location": "Changzhou, Jiangsu, China",
                "country": "China",
                "city": "Changzhou",
                "lat": 31.8112, "lng": 119.9740,
                "tier": "Tier-2",
                "reliability_score": 0.91, "quality_rating": 91.0, "otif_rate_percent": 92.5, "defect_rate_ppm": 195.0, "financial_stability": 88.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 89, "last_audit": "2026-01-30", "esg_rating": "BBB"},
                "product": {
                    "model_number": "AAC-WLG-50M-13", "manufacturer_name": "AAC Technologies",
                    "unit_price": 590.0, "lead_time_days": 11, "min_order_qty": 3500.0, "monthly_capacity": 310000.0,
                    "logistics_cost": 14.5, "packaging_cost": 6.5, "insurance_rate": 0.55, "warranty_months": 12, "delivery_terms": "CIF", "stock_on_hand": 62000.0,
                    "volume_tiers": [{"min_quantity": 3500, "max_quantity": None, "unit_price": 590.0}]
                }
            },

            # ---------------- BATTERY SUPPLIERS (8) ----------------
            {
                "category": "Battery",
                "name": "Voltix Energy Systems",
                "location": "Nagoya, Japan / Sriperumbudur Industrial Corridor",
                "country": "Japan",
                "city": "Nagoya",
                "lat": 35.1815, "lng": 136.9066,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 96.0, "otif_rate_percent": 97.2, "defect_rate_ppm": 90.0, "financial_stability": 94.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "UL 1642", "UN 38.3", "IEC 62133", "RoHS"],
                "audit_evidence": {"auditor": "UL Solutions", "audit_score": 97, "last_audit": "2026-03-10", "esg_rating": "AA"},
                "product": {
                    "model_number": "VX-5000-SIC-D2", "manufacturer_name": "Voltix Energy Systems",
                    "unit_price": 280.0, "lead_time_days": 6, "min_order_qty": 2000.0, "monthly_capacity": 600000.0,
                    "logistics_cost": 12.0, "packaging_cost": 4.5, "insurance_rate": 0.6, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 150000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 280.0},
                        {"min_quantity": 20000, "max_quantity": 79999, "unit_price": 268.0},
                        {"min_quantity": 80000, "max_quantity": None, "unit_price": 255.0},
                    ]
                }
            },
            {
                "category": "Battery",
                "name": "Amperex Technology Limited (ATL)",
                "location": "Dongguan High-Tech Industrial Zone, China",
                "country": "China",
                "city": "Dongguan",
                "lat": 22.9980, "lng": 113.8825,
                "tier": "Tier-1",
                "reliability_score": 0.98, "quality_rating": 98.2, "otif_rate_percent": 98.9, "defect_rate_ppm": 40.0, "financial_stability": 97.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "UL 1642", "UN 38.3", "IEC 62133", "IATF 16949"],
                "audit_evidence": {"auditor": "TÜV Rheinland", "audit_score": 99, "last_audit": "2026-04-12", "esg_rating": "AAA"},
                "product": {
                    "model_number": "ATL-SIC-5000MAH-100W", "manufacturer_name": "Amperex Technology Limited",
                    "unit_price": 288.0, "lead_time_days": 5, "min_order_qty": 3000.0, "monthly_capacity": 1500000.0,
                    "logistics_cost": 11.0, "packaging_cost": 4.0, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 380000.0,
                    "volume_tiers": [
                        {"min_quantity": 3000, "max_quantity": 29999, "unit_price": 288.0},
                        {"min_quantity": 30000, "max_quantity": 99999, "unit_price": 272.0},
                        {"min_quantity": 100000, "max_quantity": None, "unit_price": 258.0},
                    ]
                }
            },
            {
                "category": "Battery",
                "name": "Sunwoda Electronic Co., Ltd.",
                "location": "Baoan District, Shenzhen, China",
                "country": "China",
                "city": "Shenzhen",
                "lat": 22.5530, "lng": 113.8830,
                "tier": "Tier-1",
                "reliability_score": 0.94, "quality_rating": 94.5, "otif_rate_percent": 95.0, "defect_rate_ppm": 115.0, "financial_stability": 92.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "UL 1642", "UN 38.3", "IEC 62133"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 93, "last_audit": "2026-02-04", "esg_rating": "A"},
                "product": {
                    "model_number": "SWD-BAT-5000-SC", "manufacturer_name": "Sunwoda Electronic",
                    "unit_price": 272.0, "lead_time_days": 7, "min_order_qty": 4000.0, "monthly_capacity": 950000.0,
                    "logistics_cost": 11.5, "packaging_cost": 4.0, "insurance_rate": 0.55, "warranty_months": 18, "delivery_terms": "CIF", "stock_on_hand": 210000.0,
                    "volume_tiers": [
                        {"min_quantity": 4000, "max_quantity": 34999, "unit_price": 272.0},
                        {"min_quantity": 35000, "max_quantity": None, "unit_price": 259.0},
                    ]
                }
            },
            {
                "category": "Battery",
                "name": "BYD Lithium Battery Co.",
                "location": "Huizhou Industrial Park, Guangdong, China",
                "country": "China",
                "city": "Huizhou",
                "lat": 23.1118, "lng": 114.4156,
                "tier": "Tier-1",
                "reliability_score": 0.95, "quality_rating": 95.0, "otif_rate_percent": 96.0, "defect_rate_ppm": 100.0, "financial_stability": 96.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "IATF 16949", "UL 1642", "UN 38.3", "RoHS"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 95, "last_audit": "2026-01-22", "esg_rating": "AA"},
                "product": {
                    "model_number": "BYD-BLP-5000-SIC", "manufacturer_name": "BYD Battery Co.",
                    "unit_price": 275.0, "lead_time_days": 8, "min_order_qty": 5000.0, "monthly_capacity": 1100000.0,
                    "logistics_cost": 12.0, "packaging_cost": 4.5, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "DDP", "stock_on_hand": 240000.0,
                    "volume_tiers": [
                        {"min_quantity": 5000, "max_quantity": 39999, "unit_price": 275.0},
                        {"min_quantity": 40000, "max_quantity": None, "unit_price": 260.0},
                    ]
                }
            },
            {
                "category": "Battery",
                "name": "LG Energy Solution Ltd.",
                "location": "Ochang Plant 2, Chungcheongbuk-do, South Korea",
                "country": "South Korea",
                "city": "Ochang",
                "lat": 36.7115, "lng": 127.4250,
                "tier": "Tier-1",
                "reliability_score": 0.97, "quality_rating": 97.5, "otif_rate_percent": 98.2, "defect_rate_ppm": 55.0, "financial_stability": 97.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "UL 1642", "UN 38.3", "IEC 62133", "IATF 16949"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 98, "last_audit": "2026-03-25", "esg_rating": "AAA"},
                "product": {
                    "model_number": "LG-ES-5000-LPOUCH", "manufacturer_name": "LG Energy Solution",
                    "unit_price": 295.0, "lead_time_days": 6, "min_order_qty": 2000.0, "monthly_capacity": 800000.0,
                    "logistics_cost": 13.0, "packaging_cost": 5.0, "insurance_rate": 0.45, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 170000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 295.0},
                        {"min_quantity": 20000, "max_quantity": 79999, "unit_price": 280.0},
                        {"min_quantity": 80000, "max_quantity": None, "unit_price": 266.0},
                    ]
                }
            },
            {
                "category": "Battery",
                "name": "Samsung SDI Co., Ltd.",
                "location": "Cheonan Battery Complex, South Korea",
                "country": "South Korea",
                "city": "Cheonan",
                "lat": 36.8151, "lng": 127.1139,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 96.8, "otif_rate_percent": 97.5, "defect_rate_ppm": 65.0, "financial_stability": 96.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "UL 1642", "UN 38.3", "IEC 62133"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 96, "last_audit": "2026-02-19", "esg_rating": "AA"},
                "product": {
                    "model_number": "SDI-5000-SIC-CELL", "manufacturer_name": "Samsung SDI",
                    "unit_price": 290.0, "lead_time_days": 7, "min_order_qty": 2500.0, "monthly_capacity": 750000.0,
                    "logistics_cost": 13.0, "packaging_cost": 4.8, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 140000.0,
                    "volume_tiers": [
                        {"min_quantity": 2500, "max_quantity": 24999, "unit_price": 290.0},
                        {"min_quantity": 25000, "max_quantity": None, "unit_price": 274.0},
                    ]
                }
            },
            {
                "category": "Battery",
                "name": "TDK Corporation Energy Labs",
                "location": "Chiba Technical Center, Japan",
                "country": "Japan",
                "city": "Chiba",
                "lat": 35.6074, "lng": 140.1065,
                "tier": "Tier-1",
                "reliability_score": 0.95, "quality_rating": 95.5, "otif_rate_percent": 96.0, "defect_rate_ppm": 85.0, "financial_stability": 95.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "UL 1642", "UN 38.3", "RoHS"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 95, "last_audit": "2026-03-01", "esg_rating": "AA"},
                "product": {
                    "model_number": "TDK-SIC-5000M", "manufacturer_name": "TDK Corporation",
                    "unit_price": 284.0, "lead_time_days": 8, "min_order_qty": 3000.0, "monthly_capacity": 400000.0,
                    "logistics_cost": 13.5, "packaging_cost": 4.5, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "CIF", "stock_on_hand": 85000.0,
                    "volume_tiers": [{"min_quantity": 3000, "max_quantity": None, "unit_price": 284.0}]
                }
            },
            {
                "category": "Battery",
                "name": "Murata Manufacturing Battery Div.",
                "location": "Fukui Murata Manufacturing, Japan",
                "country": "Japan",
                "city": "Fukui",
                "lat": 35.9015, "lng": 136.1750,
                "tier": "Tier-1",
                "reliability_score": 0.97, "quality_rating": 97.0, "otif_rate_percent": 97.9, "defect_rate_ppm": 60.0, "financial_stability": 96.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "UL 1642", "UN 38.3", "IEC 62133"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 97, "last_audit": "2026-04-05", "esg_rating": "AA"},
                "product": {
                    "model_number": "MURATA-US5000-SIC", "manufacturer_name": "Murata Manufacturing",
                    "unit_price": 298.0, "lead_time_days": 6, "min_order_qty": 2000.0, "monthly_capacity": 380000.0,
                    "logistics_cost": 14.0, "packaging_cost": 5.0, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 75000.0,
                    "volume_tiers": [{"min_quantity": 2000, "max_quantity": None, "unit_price": 298.0}]
                }
            },

            # ---------------- PROCESSOR SUPPLIERS (8) ----------------
            {
                "category": "Processor",
                "name": "Krypton Silicon Fab",
                "location": "Hsinchu Science Park / Chennai Hub",
                "country": "Taiwan",
                "city": "Hsinchu",
                "lat": 24.7780, "lng": 121.0020,
                "tier": "Tier-1",
                "reliability_score": 0.97, "quality_rating": 97.0, "otif_rate_percent": 97.5, "defect_rate_ppm": 60.0, "financial_stability": 96.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 97, "last_audit": "2026-03-18", "esg_rating": "AAA"},
                "product": {
                    "model_number": "KS-4NM-OCTA-5G", "manufacturer_name": "Krypton Silicon Fab",
                    "unit_price": 1450.0, "lead_time_days": 10, "min_order_qty": 1000.0, "monthly_capacity": 300000.0,
                    "logistics_cost": 20.0, "packaging_cost": 10.0, "insurance_rate": 0.5, "warranty_months": 36, "delivery_terms": "DDP", "stock_on_hand": 65000.0,
                    "volume_tiers": [
                        {"min_quantity": 1000, "max_quantity": 9999, "unit_price": 1450.0},
                        {"min_quantity": 10000, "max_quantity": 49999, "unit_price": 1395.0},
                        {"min_quantity": 50000, "max_quantity": None, "unit_price": 1340.0},
                    ]
                }
            },
            {
                "category": "Processor",
                "name": "Qualcomm CDMA Technologies",
                "location": "San Diego, CA / Bengaluru Technology Center",
                "country": "United States",
                "city": "San Diego",
                "lat": 32.8970, "lng": -117.1950,
                "tier": "Tier-1",
                "reliability_score": 0.99, "quality_rating": 99.0, "otif_rate_percent": 99.2, "defect_rate_ppm": 30.0, "financial_stability": 99.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "3GPP Member"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 99, "last_audit": "2026-04-20", "esg_rating": "AAA"},
                "product": {
                    "model_number": "SD-8-GEN3-SM8650", "manufacturer_name": "Qualcomm Technologies Inc.",
                    "unit_price": 1520.0, "lead_time_days": 8, "min_order_qty": 2000.0, "monthly_capacity": 750000.0,
                    "logistics_cost": 22.0, "packaging_cost": 12.0, "insurance_rate": 0.45, "warranty_months": 36, "delivery_terms": "DDP", "stock_on_hand": 180000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 1520.0},
                        {"min_quantity": 20000, "max_quantity": 79999, "unit_price": 1460.0},
                        {"min_quantity": 80000, "max_quantity": None, "unit_price": 1410.0},
                    ]
                }
            },
            {
                "category": "Processor",
                "name": "MediaTek Inc.",
                "location": "Hsinchu Science Park, Taiwan / Noida Hub",
                "country": "Taiwan",
                "city": "Hsinchu",
                "lat": 24.7830, "lng": 120.9995,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 96.0, "otif_rate_percent": 96.8, "defect_rate_ppm": 70.0, "financial_stability": 95.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 95, "last_audit": "2026-02-15", "esg_rating": "AA"},
                "product": {
                    "model_number": "DIMENSITY-9300-4NM", "manufacturer_name": "MediaTek Inc.",
                    "unit_price": 1390.0, "lead_time_days": 9, "min_order_qty": 2000.0, "monthly_capacity": 600000.0,
                    "logistics_cost": 18.0, "packaging_cost": 9.0, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 145000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 1390.0},
                        {"min_quantity": 20000, "max_quantity": 69999, "unit_price": 1335.0},
                        {"min_quantity": 70000, "max_quantity": None, "unit_price": 1290.0},
                    ]
                }
            },
            {
                "category": "Processor",
                "name": "TSMC Advanced Packaging Foundry",
                "location": "Southern Taiwan Science Park, Tainan",
                "country": "Taiwan",
                "city": "Tainan",
                "lat": 23.1130, "lng": 120.2780,
                "tier": "Tier-1",
                "reliability_score": 0.99, "quality_rating": 99.5, "otif_rate_percent": 99.6, "defect_rate_ppm": 20.0, "financial_stability": 99.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "REACH", "Sony Green Partner"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 100, "last_audit": "2026-04-15", "esg_rating": "AAA"},
                "product": {
                    "model_number": "TSMC-CoWoS-N4P-SOC", "manufacturer_name": "TSMC Foundry",
                    "unit_price": 1560.0, "lead_time_days": 7, "min_order_qty": 3000.0, "monthly_capacity": 900000.0,
                    "logistics_cost": 21.0, "packaging_cost": 11.0, "insurance_rate": 0.4, "warranty_months": 36, "delivery_terms": "DDP", "stock_on_hand": 210000.0,
                    "volume_tiers": [
                        {"min_quantity": 3000, "max_quantity": 24999, "unit_price": 1560.0},
                        {"min_quantity": 25000, "max_quantity": None, "unit_price": 1495.0},
                    ]
                }
            },
            {
                "category": "Processor",
                "name": "Samsung Foundry Exynos Div.",
                "location": "Giheung / Pyeongtaek Campus, South Korea",
                "country": "South Korea",
                "city": "Pyeongtaek",
                "lat": 37.0375, "lng": 127.0540,
                "tier": "Tier-1",
                "reliability_score": 0.95, "quality_rating": 95.0, "otif_rate_percent": 95.8, "defect_rate_ppm": 85.0, "financial_stability": 96.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 94, "last_audit": "2026-02-24", "esg_rating": "AA"},
                "product": {
                    "model_number": "EXYNOS-2400-4NM", "manufacturer_name": "Samsung Foundry",
                    "unit_price": 1410.0, "lead_time_days": 9, "min_order_qty": 2500.0, "monthly_capacity": 500000.0,
                    "logistics_cost": 19.0, "packaging_cost": 9.5, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "CIF", "stock_on_hand": 110000.0,
                    "volume_tiers": [
                        {"min_quantity": 2500, "max_quantity": 19999, "unit_price": 1410.0},
                        {"min_quantity": 20000, "max_quantity": None, "unit_price": 1355.0},
                    ]
                }
            },
            {
                "category": "Processor",
                "name": "Unisoc Semiconductor Co.",
                "location": "Zhangjiang High-Tech Park, Shanghai, China",
                "country": "China",
                "city": "Shanghai",
                "lat": 31.2010, "lng": 121.5870,
                "tier": "Tier-2",
                "reliability_score": 0.91, "quality_rating": 91.5, "otif_rate_percent": 92.5, "defect_rate_ppm": 180.0, "financial_stability": 89.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 88, "last_audit": "2026-01-10", "esg_rating": "BBB"},
                "product": {
                    "model_number": "T820-5G-OCTA", "manufacturer_name": "Unisoc",
                    "unit_price": 1290.0, "lead_time_days": 13, "min_order_qty": 5000.0, "monthly_capacity": 450000.0,
                    "logistics_cost": 17.0, "packaging_cost": 8.0, "insurance_rate": 0.6, "warranty_months": 18, "delivery_terms": "CIF", "stock_on_hand": 95000.0,
                    "volume_tiers": [
                        {"min_quantity": 5000, "max_quantity": 39999, "unit_price": 1290.0},
                        {"min_quantity": 40000, "max_quantity": None, "unit_price": 1230.0},
                    ]
                }
            },
            {
                "category": "Processor",
                "name": "Broadcom Wireless Solutions",
                "location": "San Jose, CA / Bengaluru Campus",
                "country": "United States",
                "city": "San Jose",
                "lat": 37.3382, "lng": -121.8863,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 96.5, "otif_rate_percent": 97.2, "defect_rate_ppm": 65.0, "financial_stability": 97.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 96, "last_audit": "2026-03-20", "esg_rating": "AA"},
                "product": {
                    "model_number": "BCM-5G-OCTA-SOC", "manufacturer_name": "Broadcom",
                    "unit_price": 1480.0, "lead_time_days": 9, "min_order_qty": 2000.0, "monthly_capacity": 380000.0,
                    "logistics_cost": 21.0, "packaging_cost": 10.0, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 75000.0,
                    "volume_tiers": [{"min_quantity": 2000, "max_quantity": None, "unit_price": 1480.0}]
                }
            },
            {
                "category": "Processor",
                "name": "NXP Semiconductors Mobile",
                "location": "Eindhoven High Tech Campus, Netherlands",
                "country": "Netherlands",
                "city": "Eindhoven",
                "lat": 51.4136, "lng": 5.4610,
                "tier": "Tier-1",
                "reliability_score": 0.95, "quality_rating": 95.8, "otif_rate_percent": 96.5, "defect_rate_ppm": 75.0, "financial_stability": 95.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS"],
                "audit_evidence": {"auditor": "DEKRA", "audit_score": 95, "last_audit": "2026-02-18", "esg_rating": "AA"},
                "product": {
                    "model_number": "NXP-IMX-OCTA-4N", "manufacturer_name": "NXP Semiconductors",
                    "unit_price": 1465.0, "lead_time_days": 10, "min_order_qty": 2000.0, "monthly_capacity": 280000.0,
                    "logistics_cost": 23.0, "packaging_cost": 10.5, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 55000.0,
                    "volume_tiers": [{"min_quantity": 2000, "max_quantity": None, "unit_price": 1465.0}]
                }
            },

            # ---------------- STORAGE (UFS 4.0) SUPPLIERS (8) ----------------
            {
                "category": "Storage",
                "name": "Kioxia Corporation",
                "location": "Yokkaichi Plant, Mie Prefecture, Japan",
                "country": "Japan",
                "city": "Yokkaichi",
                "lat": 34.9660, "lng": 136.6250,
                "tier": "Tier-1",
                "reliability_score": 0.97, "quality_rating": 97.2, "otif_rate_percent": 98.0, "defect_rate_ppm": 70.0, "financial_stability": 95.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "REACH", "JEDEC UFS Member"],
                "audit_evidence": {"auditor": "TÜV Rheinland", "audit_score": 97, "last_audit": "2026-03-14", "esg_rating": "AA"},
                "product": {
                    "model_number": "KX-UFS4-512G-BICS6", "manufacturer_name": "Kioxia Corporation",
                    "unit_price": 340.0, "lead_time_days": 7, "min_order_qty": 1500.0, "monthly_capacity": 600000.0,
                    "logistics_cost": 12.0, "packaging_cost": 4.0, "insurance_rate": 0.45, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 160000.0,
                    "volume_tiers": [
                        {"min_quantity": 1500, "max_quantity": 14999, "unit_price": 340.0},
                        {"min_quantity": 15000, "max_quantity": 59999, "unit_price": 325.0},
                        {"min_quantity": 60000, "max_quantity": None, "unit_price": 312.0},
                    ]
                }
            },
            {
                "category": "Storage",
                "name": "Western Digital SanDisk Corp.",
                "location": "Milpitas, CA / Bengaluru Technology Center",
                "country": "United States",
                "city": "Milpitas",
                "lat": 37.4323, "lng": -121.8996,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 96.0, "otif_rate_percent": 96.8, "defect_rate_ppm": 85.0, "financial_stability": 94.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 96, "last_audit": "2026-02-20", "esg_rating": "A+"},
                "product": {
                    "model_number": "WD-IF-UFS40-512G", "manufacturer_name": "Western Digital",
                    "unit_price": 345.0, "lead_time_days": 8, "min_order_qty": 2000.0, "monthly_capacity": 550000.0,
                    "logistics_cost": 13.0, "packaging_cost": 4.0, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 135000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 345.0},
                        {"min_quantity": 20000, "max_quantity": 69999, "unit_price": 330.0},
                        {"min_quantity": 70000, "max_quantity": None, "unit_price": 316.0},
                    ]
                }
            },
            {
                "category": "Storage",
                "name": "Samsung Semiconductor V-NAND Division",
                "location": "Pyeongtaek Campus Line 3, South Korea",
                "country": "South Korea",
                "city": "Pyeongtaek",
                "lat": 37.0390, "lng": 127.0560,
                "tier": "Tier-1",
                "reliability_score": 0.98, "quality_rating": 98.4, "otif_rate_percent": 99.0, "defect_rate_ppm": 42.0, "financial_stability": 98.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS", "REACH", "Sony Green Partner"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 99, "last_audit": "2026-04-10", "esg_rating": "AAA"},
                "product": {
                    "model_number": "SEC-KM8V-512GB-UFS40", "manufacturer_name": "Samsung Electronics",
                    "unit_price": 355.0, "lead_time_days": 5, "min_order_qty": 2000.0, "monthly_capacity": 950000.0,
                    "logistics_cost": 12.5, "packaging_cost": 4.5, "insurance_rate": 0.4, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 240000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 14999, "unit_price": 355.0},
                        {"min_quantity": 15000, "max_quantity": 59999, "unit_price": 338.0},
                        {"min_quantity": 60000, "max_quantity": None, "unit_price": 322.0},
                    ]
                }
            },
            {
                "category": "Storage",
                "name": "SK Hynix NAND Division",
                "location": "Cheongju M15 Fab, Chungcheongbuk-do, South Korea",
                "country": "South Korea",
                "city": "Cheongju",
                "lat": 36.6358, "lng": 127.4914,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 96.2, "otif_rate_percent": 97.0, "defect_rate_ppm": 78.0, "financial_stability": 95.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 96, "last_audit": "2026-03-02", "esg_rating": "AA"},
                "product": {
                    "model_number": "SKH-4D-NAND-512G-UFS4", "manufacturer_name": "SK Hynix",
                    "unit_price": 338.0, "lead_time_days": 7, "min_order_qty": 2000.0, "monthly_capacity": 700000.0,
                    "logistics_cost": 12.0, "packaging_cost": 4.0, "insurance_rate": 0.45, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 175000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 338.0},
                        {"min_quantity": 20000, "max_quantity": 69999, "unit_price": 322.0},
                        {"min_quantity": 70000, "max_quantity": None, "unit_price": 308.0},
                    ]
                }
            },
            {
                "category": "Storage",
                "name": "Yangtze Memory Technologies (YMTC)",
                "location": "Wuhan National Memory Base, Hubei, China",
                "country": "China",
                "city": "Wuhan",
                "lat": 30.5120, "lng": 114.4210,
                "tier": "Tier-2",
                "reliability_score": 0.91, "quality_rating": 91.5, "otif_rate_percent": 92.5, "defect_rate_ppm": 160.0, "financial_stability": 91.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "CEPREI", "audit_score": 89, "last_audit": "2025-12-18", "esg_rating": "BBB"},
                "product": {
                    "model_number": "YMTC-X3-UFS40-512G", "manufacturer_name": "YMTC",
                    "unit_price": 315.0, "lead_time_days": 11, "min_order_qty": 4000.0, "monthly_capacity": 500000.0,
                    "logistics_cost": 13.5, "packaging_cost": 3.5, "insurance_rate": 0.55, "warranty_months": 18, "delivery_terms": "DDP", "stock_on_hand": 110000.0,
                    "volume_tiers": [
                        {"min_quantity": 4000, "max_quantity": 29999, "unit_price": 315.0},
                        {"min_quantity": 30000, "max_quantity": None, "unit_price": 298.0},
                    ]
                }
            },
            {
                "category": "Storage",
                "name": "Micron Technology NAND Fab",
                "location": "Woodlands Industrial Park, Singapore",
                "country": "Singapore",
                "city": "Singapore",
                "lat": 1.4420, "lng": 103.7850,
                "tier": "Tier-1",
                "reliability_score": 0.97, "quality_rating": 97.0, "otif_rate_percent": 97.8, "defect_rate_ppm": 68.0, "financial_stability": 96.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "IATF 16949", "RoHS"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 97, "last_audit": "2026-03-28", "esg_rating": "AA"},
                "product": {
                    "model_number": "MIC-UFS40-232L-512G", "manufacturer_name": "Micron Technology",
                    "unit_price": 348.0, "lead_time_days": 6, "min_order_qty": 2000.0, "monthly_capacity": 620000.0,
                    "logistics_cost": 11.5, "packaging_cost": 4.0, "insurance_rate": 0.45, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 150000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 348.0},
                        {"min_quantity": 20000, "max_quantity": None, "unit_price": 328.0},
                    ]
                }
            },
            {
                "category": "Storage",
                "name": "Phison Electronics Corp.",
                "location": "Jhunan, Miaoli County, Taiwan",
                "country": "Taiwan",
                "city": "Jhunan",
                "lat": 24.6880, "lng": 120.8750,
                "tier": "Tier-2",
                "reliability_score": 0.92, "quality_rating": 92.5, "otif_rate_percent": 93.8, "defect_rate_ppm": 140.0, "financial_stability": 90.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 91, "last_audit": "2026-01-20", "esg_rating": "A"},
                "product": {
                    "model_number": "PHISON-PS5025-UFS4", "manufacturer_name": "Phison Electronics",
                    "unit_price": 328.0, "lead_time_days": 10, "min_order_qty": 3000.0, "monthly_capacity": 320000.0,
                    "logistics_cost": 12.0, "packaging_cost": 3.8, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "CIF", "stock_on_hand": 75000.0,
                    "volume_tiers": [{"min_quantity": 3000, "max_quantity": None, "unit_price": 328.0}]
                }
            },
            {
                "category": "Storage",
                "name": "Silicon Motion Technology (SMI)",
                "location": "Hsinchu Science Park, Taiwan",
                "country": "Taiwan",
                "city": "Hsinchu",
                "lat": 24.7810, "lng": 121.0010,
                "tier": "Tier-2",
                "reliability_score": 0.91, "quality_rating": 91.8, "otif_rate_percent": 93.0, "defect_rate_ppm": 155.0, "financial_stability": 89.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 90, "last_audit": "2026-02-08", "esg_rating": "A"},
                "product": {
                    "model_number": "SMI-SM2756-UFS40", "manufacturer_name": "Silicon Motion",
                    "unit_price": 322.0, "lead_time_days": 10, "min_order_qty": 3000.0, "monthly_capacity": 280000.0,
                    "logistics_cost": 12.0, "packaging_cost": 3.8, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "FOB", "stock_on_hand": 65000.0,
                    "volume_tiers": [{"min_quantity": 3000, "max_quantity": None, "unit_price": 322.0}]
                }
            },

            # ---------------- SENSORS (FINGERPRINT/BIOMETRIC) SUPPLIERS (8) ----------------
            {
                "category": "Sensors",
                "name": "Goodix Technology Inc.",
                "location": "Shenzhen Software Park, China / Noida R&D",
                "country": "China",
                "city": "Shenzhen",
                "lat": 22.5370, "lng": 113.9450,
                "tier": "Tier-1",
                "reliability_score": 0.96, "quality_rating": 96.0, "otif_rate_percent": 96.8, "defect_rate_ppm": 95.0, "financial_stability": 94.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "FIDO Certified"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 96, "last_audit": "2026-03-16", "esg_rating": "AA"},
                "product": {
                    "model_number": "GX-ULTRA3D-FP-2030", "manufacturer_name": "Goodix Technology",
                    "unit_price": 115.0, "lead_time_days": 6, "min_order_qty": 2000.0, "monthly_capacity": 900000.0,
                    "logistics_cost": 6.5, "packaging_cost": 2.5, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "DDP", "stock_on_hand": 210000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 115.0},
                        {"min_quantity": 20000, "max_quantity": 79999, "unit_price": 108.0},
                        {"min_quantity": 80000, "max_quantity": None, "unit_price": 102.0},
                    ]
                }
            },
            {
                "category": "Sensors",
                "name": "Qualcomm 3D Sonic Sensors",
                "location": "San Diego, CA / Bengaluru Technology Park",
                "country": "United States",
                "city": "San Diego",
                "lat": 32.8980, "lng": -117.1940,
                "tier": "Tier-1",
                "reliability_score": 0.98, "quality_rating": 98.2, "otif_rate_percent": 98.8, "defect_rate_ppm": 45.0, "financial_stability": 98.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "FIDO Certified"],
                "audit_evidence": {"auditor": "DNV GL", "audit_score": 98, "last_audit": "2026-04-18", "esg_rating": "AAA"},
                "product": {
                    "model_number": "QCOM-3D-SONIC-MAX-GEN2", "manufacturer_name": "Qualcomm Technologies",
                    "unit_price": 128.0, "lead_time_days": 5, "min_order_qty": 2000.0, "monthly_capacity": 650000.0,
                    "logistics_cost": 7.5, "packaging_cost": 3.0, "insurance_rate": 0.45, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 140000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 14999, "unit_price": 128.0},
                        {"min_quantity": 15000, "max_quantity": 59999, "unit_price": 120.0},
                        {"min_quantity": 60000, "max_quantity": None, "unit_price": 114.0},
                    ]
                }
            },
            {
                "category": "Sensors",
                "name": "Bosch Sensortec GmbH",
                "location": "Reutlingen Sensor Center, Germany",
                "country": "Germany",
                "city": "Reutlingen",
                "lat": 48.4914, "lng": 9.2043,
                "tier": "Tier-1",
                "reliability_score": 0.98, "quality_rating": 98.5, "otif_rate_percent": 99.1, "defect_rate_ppm": 38.0, "financial_stability": 97.0, "is_preferred": True, "status": "active",
                "certifications": ["ISO 9001", "IATF 16949", "ISO 14001", "RoHS", "REACH"],
                "audit_evidence": {"auditor": "TÜV SÜD", "audit_score": 99, "last_audit": "2026-04-02", "esg_rating": "AAA"},
                "product": {
                    "model_number": "BST-US-BIO-3D", "manufacturer_name": "Bosch Sensortec",
                    "unit_price": 122.0, "lead_time_days": 7, "min_order_qty": 2000.0, "monthly_capacity": 550000.0,
                    "logistics_cost": 8.0, "packaging_cost": 3.0, "insurance_rate": 0.45, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 125000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 122.0},
                        {"min_quantity": 20000, "max_quantity": None, "unit_price": 115.0},
                    ]
                }
            },
            {
                "category": "Sensors",
                "name": "STMicroelectronics MEMS Unit",
                "location": "Agrate Brianza Fab, Milan, Italy",
                "country": "Italy",
                "city": "Milan",
                "lat": 45.5780, "lng": 9.3520,
                "tier": "Tier-1",
                "reliability_score": 0.95, "quality_rating": 95.8, "otif_rate_percent": 96.5, "defect_rate_ppm": 75.0, "financial_stability": 95.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "AFNOR", "audit_score": 95, "last_audit": "2026-03-08", "esg_rating": "AA"},
                "product": {
                    "model_number": "STM-PMUT-3D-SENSOR", "manufacturer_name": "STMicroelectronics",
                    "unit_price": 118.0, "lead_time_days": 8, "min_order_qty": 2500.0, "monthly_capacity": 450000.0,
                    "logistics_cost": 8.5, "packaging_cost": 2.8, "insurance_rate": 0.5, "warranty_months": 24, "delivery_terms": "DDP", "stock_on_hand": 90000.0,
                    "volume_tiers": [
                        {"min_quantity": 2500, "max_quantity": 24999, "unit_price": 118.0},
                        {"min_quantity": 25000, "max_quantity": None, "unit_price": 111.0},
                    ]
                }
            },
            {
                "category": "Sensors",
                "name": "TDK InvenSense Sensors",
                "location": "San Jose, CA / Tokyo Labs",
                "country": "United States",
                "city": "San Jose",
                "lat": 37.3360, "lng": -121.8900,
                "tier": "Tier-1",
                "reliability_score": 0.95, "quality_rating": 95.2, "otif_rate_percent": 96.0, "defect_rate_ppm": 80.0, "financial_stability": 94.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "BSI", "audit_score": 94, "last_audit": "2026-02-14", "esg_rating": "A+"},
                "product": {
                    "model_number": "TDK-IVS-ULTRA-FP", "manufacturer_name": "InvenSense TDK",
                    "unit_price": 114.0, "lead_time_days": 8, "min_order_qty": 3000.0, "monthly_capacity": 500000.0,
                    "logistics_cost": 7.5, "packaging_cost": 2.5, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "CIF", "stock_on_hand": 110000.0,
                    "volume_tiers": [{"min_quantity": 3000, "max_quantity": None, "unit_price": 114.0}]
                }
            },
            {
                "category": "Sensors",
                "name": "AMS-OSRAM Optical & Acoustic",
                "location": "Premstaetten Sensor Fab, Austria",
                "country": "Austria",
                "city": "Premstaetten",
                "lat": 46.9630, "lng": 15.3950,
                "tier": "Tier-1",
                "reliability_score": 0.94, "quality_rating": 94.8, "otif_rate_percent": 95.5, "defect_rate_ppm": 90.0, "financial_stability": 92.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS"],
                "audit_evidence": {"auditor": "TÜV Austria", "audit_score": 93, "last_audit": "2026-01-26", "esg_rating": "A"},
                "product": {
                    "model_number": "AMS-TCS-3D-FP-MOD", "manufacturer_name": "AMS OSRAM",
                    "unit_price": 119.0, "lead_time_days": 9, "min_order_qty": 3000.0, "monthly_capacity": 380000.0,
                    "logistics_cost": 8.0, "packaging_cost": 2.8, "insurance_rate": 0.5, "warranty_months": 18, "delivery_terms": "DDP", "stock_on_hand": 75000.0,
                    "volume_tiers": [{"min_quantity": 3000, "max_quantity": None, "unit_price": 119.0}]
                }
            },
            {
                "category": "Sensors",
                "name": "Knowles Corp. Biometrics Div.",
                "location": "Itasca, IL / Penang Malaysia Facility",
                "country": "Malaysia",
                "city": "Penang",
                "lat": 5.4164, "lng": 100.3327,
                "tier": "Tier-2",
                "reliability_score": 0.92, "quality_rating": 92.5, "otif_rate_percent": 93.5, "defect_rate_ppm": 135.0, "financial_stability": 90.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "RoHS"],
                "audit_evidence": {"auditor": "SGS", "audit_score": 91, "last_audit": "2026-02-28", "esg_rating": "A"},
                "product": {
                    "model_number": "KNW-ULTRA-SENSE-3D", "manufacturer_name": "Knowles Corporation",
                    "unit_price": 110.0, "lead_time_days": 10, "min_order_qty": 4000.0, "monthly_capacity": 350000.0,
                    "logistics_cost": 7.0, "packaging_cost": 2.5, "insurance_rate": 0.5, "warranty_months": 12, "delivery_terms": "CIF", "stock_on_hand": 85000.0,
                    "volume_tiers": [{"min_quantity": 4000, "max_quantity": None, "unit_price": 110.0}]
                }
            },
            {
                "category": "Sensors",
                "name": "Vishay Intertechnology Sensor Labs",
                "location": "Pune Hinjewadi Tech Park, India",
                "country": "India",
                "city": "Pune",
                "lat": 18.5913, "lng": 73.7389,
                "tier": "Tier-2",
                "reliability_score": 0.93, "quality_rating": 93.0, "otif_rate_percent": 94.5, "defect_rate_ppm": 125.0, "financial_stability": 91.0, "is_preferred": False, "status": "active",
                "certifications": ["ISO 9001", "ISO 14001", "RoHS", "Make in India Certified"],
                "audit_evidence": {"auditor": "TÜV SÜD South Asia", "audit_score": 92, "last_audit": "2026-03-20", "esg_rating": "A"},
                "product": {
                    "model_number": "VSH-IN-3DFP-GEN1", "manufacturer_name": "Vishay Intertechnology",
                    "unit_price": 108.0, "lead_time_days": 4, "min_order_qty": 2000.0, "monthly_capacity": 420000.0,
                    "logistics_cost": 4.5, "packaging_cost": 2.0, "insurance_rate": 0.4, "warranty_months": 18, "delivery_terms": "DDP", "stock_on_hand": 95000.0,
                    "volume_tiers": [
                        {"min_quantity": 2000, "max_quantity": 19999, "unit_price": 108.0},
                        {"min_quantity": 20000, "max_quantity": None, "unit_price": 101.0},
                    ]
                }
            },
        ]

        count_created_suppliers = 0
        count_updated_suppliers = 0
        count_catalog_items = 0

        for sm in suppliers_master:
            category = sm["category"]
            comp = component_map.get(category)
            if not comp:
                continue

            supp = db.query(SupplierProfile).filter(SupplierProfile.name == sm["name"]).first()
            if not supp:
                supp = SupplierProfile(
                    id=str(uuid.uuid4()),
                    name=sm["name"],
                    category=category,
                    location=sm["location"],
                    country=sm["country"],
                    city=sm["city"],
                    lat=sm["lat"],
                    lng=sm["lng"],
                    tier=sm["tier"],
                    reliability_score=sm["reliability_score"],
                    quality_rating=sm["quality_rating"],
                    otif_rate_percent=sm["otif_rate_percent"],
                    defect_rate_ppm=sm["defect_rate_ppm"],
                    financial_stability_score=sm["financial_stability"],
                    is_preferred=sm["is_preferred"],
                    status=sm["status"],
                    certifications=sm["certifications"],
                    audit_evidence_json=sm["audit_evidence"],
                    data_provenance="synthetic",
                )
                db.add(supp)
                db.commit()
                db.refresh(supp)
                count_created_suppliers += 1
            else:
                # Update with rich metadata
                supp.category = category
                supp.location = sm["location"]
                supp.country = sm["country"]
                supp.city = sm["city"]
                supp.lat = sm["lat"]
                supp.lng = sm["lng"]
                supp.tier = sm["tier"]
                supp.reliability_score = sm["reliability_score"]
                supp.quality_rating = sm["quality_rating"]
                supp.otif_rate_percent = sm["otif_rate_percent"]
                supp.defect_rate_ppm = sm["defect_rate_ppm"]
                supp.financial_stability_score = sm["financial_stability"]
                supp.is_preferred = sm["is_preferred"]
                supp.status = sm["status"]
                supp.certifications = sm["certifications"]
                supp.audit_evidence_json = sm["audit_evidence"]
                supp.data_provenance = "synthetic"
                db.commit()
                count_updated_suppliers += 1

            # Check or create SupplierCatalogItem
            p = sm["product"]
            cat_item = db.query(SupplierCatalogItem).filter(
                SupplierCatalogItem.supplier_profile_id == supp.id,
                SupplierCatalogItem.component_id == comp.id,
            ).first()

            if not cat_item:
                cat_item = SupplierCatalogItem(
                    id=str(uuid.uuid4()),
                    supplier_profile_id=str(supp.id),
                    component_id=str(comp.id),
                    model_number=p["model_number"],
                    manufacturer_name=p["manufacturer_name"],
                    unit_price=p["unit_price"],
                    currency="INR",
                    lead_time_days=p["lead_time_days"],
                    min_order_qty=p["min_order_qty"],
                    monthly_capacity=p["monthly_capacity"],
                    logistics_cost_per_unit=p["logistics_cost"],
                    packaging_cost_per_unit=p["packaging_cost"],
                    insurance_rate_percent=p["insurance_rate"],
                    tax_rate_percent=18.0,
                    stock_on_hand=p["stock_on_hand"],
                    delivery_terms=p["delivery_terms"],
                    warranty_months=p["warranty_months"],
                    specifications_json=comp.specifications_json,
                    volume_tiers_json=p["volume_tiers"],
                    quality_certifications=sm["certifications"],
                    internal_unit_cost=round(p["unit_price"] * 0.72, 2),  # Private seller floor margin
                    floor_margin_percent=14.0,
                    payment_terms="Net 30",
                    quality_grade="Grade A+" if sm["tier"] == "Tier-1" else "Grade A",
                    is_active=(sm["status"] == "active"),
                )
                db.add(cat_item)
                count_catalog_items += 1
            else:
                cat_item.model_number = p["model_number"]
                cat_item.manufacturer_name = p["manufacturer_name"]
                cat_item.unit_price = p["unit_price"]
                cat_item.lead_time_days = p["lead_time_days"]
                cat_item.min_order_qty = p["min_order_qty"]
                cat_item.monthly_capacity = p["monthly_capacity"]
                cat_item.logistics_cost_per_unit = p["logistics_cost"]
                cat_item.packaging_cost_per_unit = p["packaging_cost"]
                cat_item.insurance_rate_percent = p["insurance_rate"]
                cat_item.tax_rate_percent = 18.0
                cat_item.stock_on_hand = p["stock_on_hand"]
                cat_item.delivery_terms = p["delivery_terms"]
                cat_item.warranty_months = p["warranty_months"]
                cat_item.volume_tiers_json = p["volume_tiers"]
                cat_item.specifications_json = comp.specifications_json
                cat_item.quality_certifications = sm["certifications"]
                cat_item.is_active = (sm["status"] == "active")
            db.commit()

        # Normalize SQLite foreign key representations for join safety (only on SQLite)
        if "sqlite" in str(db.bind.url):
            from sqlalchemy import text
            db.execute(text("UPDATE supplier_catalog SET supplier_profile_id = REPLACE(supplier_profile_id, '-', ''), component_id = REPLACE(component_id, '-', '')"))
            db.execute(text("UPDATE supplier_priorities SET supplier_profile_id = REPLACE(supplier_profile_id, '-', ''), component_id = REPLACE(component_id, '-', ''), buyer_org_id = REPLACE(buyer_org_id, '-', '')"))
            db.execute(text("UPDATE buyer_shortlists SET supplier_profile_id = REPLACE(supplier_profile_id, '-', ''), component_id = REPLACE(component_id, '-', ''), buyer_org_id = REPLACE(buyer_org_id, '-', '')"))
            db.commit()

        print(f"Phase 1 Seeding Complete:")
        print(f"  - Created {count_created_suppliers} new suppliers")
        print(f"  - Updated {count_updated_suppliers} existing suppliers")
        print(f"  - Created/Updated {count_catalog_items} catalog offerings")
        total_supps = db.query(SupplierProfile).count()
        total_items = db.query(SupplierCatalogItem).count()
        print(f"  - Total Suppliers in Database: {total_supps}")
        print(f"  - Total Catalog Items in Database: {total_items}")

    finally:
        db.close()


if __name__ == "__main__":
    seed_phase1_sourcing_data()
