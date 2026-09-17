import asyncio
import random
from datetime import date, datetime, timedelta
from typing import List, Dict
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.core.init_db import init_database
from app.models import (
    User,
    UserRole,
    Location,
    LocationType,
    Supplier,
    SupplierProfile,
    SupplierPrice,
    SupplierCapacity,
    SupplierPerformance,
    SupplierTier,
    SupplierStatus,
    ProductCategory,
    Product,
    Contract,
    ContractStatus,
    PurchaseOrder,
    PurchaseOrderItem,
    Shipment,
    OrderStatus,
    ShipmentStatus,
    Inventory,
    DemandHistory,
    DemandForecast,
    RiskEvent,
    RiskScore,
    ExternalSignal,
    RiskCategory,
    RiskSeverity,
    RiskStatus,
    Opportunity,
    OpportunityType,
    OpportunityStatus,
    Policy,
    PolicyType,
    PolicyEnforcementLevel,
    AuditLog,
    AuditAction,
)


async def seed_database():
    """Seed comprehensive, realistic supply-chain dataset for RECONCILE."""
    await init_database()
    
    async with AsyncSessionLocal() as session:
        # Check if already seeded
        existing_suppliers = await session.execute(select(Supplier))
        if existing_suppliers.scalars().first():
            print("Database is already seeded. Skipping...")
            return

        print("Seeding RECONCILE enterprise supply chain data...")

        # 1. Users & Roles
        users = [
            User(
                email="admin@reconcile.ai",
                hashed_password="pbkdf2:sha256:dummyhash_admin",
                full_name="Elena Vance (Supply Chain VP)",
                role=UserRole.ADMIN,
                department="Executive Operations",
            ),
            User(
                email="procurement@reconcile.ai",
                hashed_password="pbkdf2:sha256:dummyhash_proc",
                full_name="Marcus Reed (Head of Procurement)",
                role=UserRole.PROCUREMENT_MANAGER,
                department="Global Sourcing",
            ),
            User(
                email="analyst@reconcile.ai",
                hashed_password="pbkdf2:sha256:dummyhash_ana",
                full_name="Dr. Sophia Chen (Lead Supply Chain Analyst)",
                role=UserRole.ANALYST,
                department="Decision Intelligence",
            ),
            User(
                email="approver@reconcile.ai",
                hashed_password="pbkdf2:sha256:dummyhash_app",
                full_name="David Thorne (Finance Director)",
                role=UserRole.APPROVER,
                department="Corporate Finance",
            ),
        ]
        session.add_all(users)
        await session.flush()

        # 2. Locations (Enterprise Hubs, Ports, Supplier Sites)
        locations_data = [
            ("LOC-WH-NA01", "North America Central Distribution Hub", LocationType.CENTRAL_WAREHOUSE, "Chicago", "IL", "United States", "NA", 41.8781, -87.6298),
            ("LOC-WH-EU01", "European Logistics Center", LocationType.REGIONAL_HUB, "Rotterdam", "South Holland", "Netherlands", "EMEA", 51.9244, 4.4777),
            ("LOC-WH-AP01", "APAC Fulfilment Warehouse", LocationType.REGIONAL_HUB, "Singapore", "Central", "Singapore", "APAC", 1.3521, 103.8198),
            ("LOC-PLANT-TX", "Austin Gigafactory & Assembly Plant", LocationType.MANUFACTURING_PLANT, "Austin", "TX", "United States", "NA", 30.2672, -97.7431),
            ("LOC-PORT-SHA", "Port of Shanghai Marine Gateway", LocationType.PORT_OF_ENTRY, "Shanghai", "Shanghai", "China", "APAC", 31.2304, 121.4737),
            ("LOC-PORT-LA", "Port of Los Angeles Container Terminal", LocationType.PORT_OF_ENTRY, "Los Angeles", "CA", "United States", "NA", 33.7432, -118.2673),
            ("LOC-PORT-ROT", "Port of Rotterdam Terminal Gateway", LocationType.PORT_OF_ENTRY, "Rotterdam", "South Holland", "Netherlands", "EMEA", 51.9500, 4.1333),
        ]
        locations = [
            Location(code=c, name=n, type=t, city=ci, state_province=s, country=co, region=r, latitude=lat, longitude=lon)
            for c, n, t, ci, s, co, r, lat, lon in locations_data
        ]
        session.add_all(locations)
        await session.flush()
        loc_map = {loc.code: loc for loc in locations}

        # 3. Product Categories (5 realistic categories)
        categories_data = [
            ("CAT-SEMI", "Microcontrollers & Semiconductors", "High-value integrated circuits, MCUs, DSPs, and power ICs."),
            ("CAT-BATT", "Batteries & Power Storage", "Lithium-ion cells, battery management systems, and high-density packs."),
            ("CAT-MECH", "Precision Machining & Structural Alloys", "CNC milled aerospace-grade aluminum, titanium brackets, and chassis."),
            ("CAT-PASS", "Passive Components & Optics", "Surface mount capacitors, high-precision resistors, and optical lenses."),
            ("CAT-PACK", "Industrial Packaging & Thermal Enclosures", "ESD shielding, thermal conductive pads, and protective enclosures."),
        ]
        categories = [
            ProductCategory(code=c, name=n, description=d)
            for c, n, d in categories_data
        ]
        session.add_all(categories)
        await session.flush()
        cat_map = {cat.code: cat for cat in categories}

        # 4. Products (55 distinct realistic SKUs)
        products_info = [
            # Semiconductors (12 SKUs)
            ("CAT-SEMI", "MCU-32X-PRO", "High-Performance 32-Bit Dual Core MCU", 14.50, 5000, 1000, 2000, True),
            ("CAT-SEMI", "FPGA-GEN5-ULTRA", "Ultra-Low Latency DSP FPGA Module", 85.00, 1500, 300, 600, True),
            ("CAT-SEMI", "PWR-IC-900V", "High-Efficiency GaN Power Regulator IC", 6.80, 8000, 1500, 3200, True),
            ("CAT-SEMI", "IMU-6D-PRECISION", "6-Axis Precision Inertial Measurement Unit", 12.20, 6000, 1200, 2400, False),
            ("CAT-SEMI", "ADC-24BIT-QUAD", "24-Bit Quad Channel Low-Noise ADC", 9.40, 4000, 800, 1600, False),
            ("CAT-SEMI", "BLE-WIFI6-SOC", "Integrated Wi-Fi 6 / BLE 5.3 SoC", 5.20, 12000, 2500, 5000, False),
            ("CAT-SEMI", "FLASH-512GB-NVME", "Industrial High-Endurance NVMe Flash 512GB", 42.00, 3000, 600, 1200, True),
            ("CAT-SEMI", "SECURE-TPM-30", "Cryptographic Hardware TPM 3.0 Element", 3.75, 10000, 2000, 4000, True),
            ("CAT-SEMI", "RF-TRANS-24G", "24GHz High Frequency Radar Transceiver", 28.50, 2500, 500, 1000, True),
            ("CAT-SEMI", "GATE-DRV-DUAL", "Automotive Isolated Gate Driver IC", 4.10, 9000, 1800, 3600, False),
            ("CAT-SEMI", "MEMS-PRESSURE-01", "Precision Barometric & Pressure Sensor", 3.10, 7500, 1500, 3000, False),
            ("CAT-SEMI", "CAN-FD-TRANS-IND", "Industrial Isolated CAN-FD Transceiver", 2.20, 15000, 3000, 6000, False),
            
            # Batteries & Energy (11 SKUs)
            ("CAT-BATT", "CELL-21700-50E", "High-Capacity 5000mAh 21700 Cylindrical Cell", 3.85, 30000, 6000, 12000, True),
            ("CAT-BATT", "CELL-4680-POW", "Next-Gen 4680 High-Discharge Power Cell", 9.20, 15000, 3000, 6000, True),
            ("CAT-BATT", "BMS-48V-100A", "Intelligent 48V 100A Battery Management System", 64.00, 2000, 400, 800, True),
            ("CAT-BATT", "SOLID-PACK-5KWH", "Modular 5.2kWh Solid-State High Safety Pack", 890.00, 300, 60, 120, True),
            ("CAT-BATT", "BUSBAR-COPPER-8P", "Nickel-Plated Copper Interconnect Busbar", 1.45, 25000, 5000, 10000, False),
            ("CAT-BATT", "THERMAL-FUSE-300A", "Fast-Blow Pyrofuse 300A Disconnect", 18.50, 4000, 800, 1600, True),
            ("CAT-BATT", "NTC-TEMP-ARRAY", "Multi-Point Pack Temperature Sensor Harness", 2.90, 8000, 1600, 3200, False),
            ("CAT-BATT", "SUPERCAP-500F", "High-Cycle 3.0V 500F Supercapacitor Cell", 7.60, 6000, 1200, 2400, False),
            ("CAT-BATT", "SHUNT-CURRENT-01", "0.1% Precision Shunt Current Sensor 500A", 11.00, 3500, 700, 1400, False),
            ("CAT-BATT", "CELL-PRISM-100AH", "LFP Prismatic 3.2V 100Ah Deep Cycle Cell", 48.00, 4000, 800, 1600, True),
            ("CAT-BATT", "HARNESS-HV-ORANGE", "Shielded 1000V Orange High Voltage Harness", 22.00, 3000, 600, 1200, False),

            # Precision Machining (11 SKUs)
            ("CAT-MECH", "CNC-ALUM-CHASSIS-V2", "5-Axis CNC Milled Anodized Aluminum Enclosure", 125.00, 1200, 250, 500, True),
            ("CAT-MECH", "TITANIUM-BRACKET-M4", "Grade 5 Titanium Structural Bracket", 45.00, 3000, 600, 1200, False),
            ("CAT-MECH", "COPPER-HEATPIPE-8MM", "Sintered Copper Vapor Chamber Heatpipe", 8.40, 10000, 2000, 4000, False),
            ("CAT-MECH", "COLDPLATE-LIQUID-01", "Direct Liquid Cooling Coldplate Block", 78.00, 1500, 300, 600, True),
            ("CAT-MECH", "SHAFT-STEEL-PREC", "Hardened Ground Precision Rotor Shaft", 16.50, 5000, 1000, 2000, False),
            ("CAT-MECH", "BEARING-CERAMIC-608", "Hybrid Ceramic Ultra-Low Friction Bearing", 14.00, 8000, 1600, 3200, False),
            ("CAT-MECH", "EXTRUSION-HEAT-1M", "Custom Heavy Extruded Aluminum Heatsink 1m", 21.00, 4000, 800, 1600, False),
            ("CAT-MECH", "SEAL-VITON-O-RING", "High-Temp Viton Fluoropolymer O-Ring Pack", 1.10, 30000, 6000, 12000, False),
            ("CAT-MECH", "SCREW-TITANIUM-M3", "M3x8 Torx Precision Titanium Fastener (100pk)", 18.00, 5000, 1000, 2000, False),
            ("CAT-MECH", "GASKET-IP68-SIL", "Die-Cut Conductive Silicone IP68 Gasket", 3.20, 12000, 2400, 4800, False),
            ("CAT-MECH", "ROTOR-BALANCED-03", "Precision Dynamically Balanced High-RPM Rotor", 95.00, 1000, 200, 400, True),

            # Passives & Optics (11 SKUs)
            ("CAT-PASS", "CAP-SMD-100UF-50V", "MLCC 100uF 50V X7R 1210 Ceramic Capacitor", 0.45, 100000, 20000, 40000, False),
            ("CAT-PASS", "RES-PREC-001PCT", "Ultra-Precision 0.01% Low-Drift Resistor", 1.80, 25000, 5000, 10000, False),
            ("CAT-PASS", "OPT-LENS-Z3-AR", "Multi-Coated AR Precision Glass Aspheric Lens", 34.00, 3000, 600, 1200, True),
            ("CAT-PASS", "INDUCTOR-SHIELD-10U", "High-Current Shielded Power Inductor 10uH", 0.95, 50000, 10000, 20000, False),
            ("CAT-PASS", "CRYSTAL-OSC-40MHZ", "Temperature-Compensated TCXO 40MHz Oscillator", 2.40, 20000, 4000, 8000, False),
            ("CAT-PASS", "OPT-PRISM-RGB", "High-Transmittance Optical Beam-Splitter Prism", 52.00, 1500, 300, 600, True),
            ("CAT-PASS", "FERRITE-BEAD-0805", "High-Impedance EMI Suppression Ferrite Bead", 0.12, 150000, 30000, 60000, False),
            ("CAT-PASS", "FIBER-CABLE-OM4", "Industrial Armored OM4 Multimode Fiber 5m", 15.50, 4000, 800, 1600, False),
            ("CAT-PASS", "PHOTODIODE-ARRAY-8", "8-Element High-Speed PIN Photodiode Array", 19.80, 3500, 700, 1400, False),
            ("CAT-PASS", "VARISTOR-MOV-400V", "Surge Protection Metal Oxide Varistor 400V", 0.65, 40000, 8000, 16000, False),
            ("CAT-PASS", "RELAY-SOLIDSTATE-60A", "Opto-Isolated AC/DC Solid State Relay 60A", 16.20, 3000, 600, 1200, False),

            # Packaging & Thermal (10 SKUs)
            ("CAT-PACK", "ESD-SHIELD-BOX-L", "Conductive Corrugated ESD Shielding Box (Large)", 4.50, 8000, 1500, 3000, False),
            ("CAT-PACK", "THERMAL-PAD-5W-MK", "High-Performance 5W/mK Gap Filler Pad Sheet", 8.90, 6000, 1200, 2400, False),
            ("CAT-PACK", "POLY-PACK-FOAM-HD", "Custom Die-Cut High-Density Ethafoam Cushion", 3.10, 10000, 2000, 4000, False),
            ("CAT-PACK", "DESICCANT-BAG-100G", "Industrial Silica Gel Desiccant Unit Pack", 0.35, 40000, 8000, 16000, False),
            ("CAT-PACK", "VACUUM-SEAL-BAG", "Moisture Barrier Heat-Sealable Foil Bag 50pk", 12.00, 5000, 1000, 2000, False),
            ("CAT-PACK", "POTTING-RESIN-2PART", "Thermal Conductive Flame-Retardant Epoxy Resin", 24.50, 2000, 400, 800, False),
            ("CAT-PACK", "TAMPER-LABEL-RFID", "RFID Embedded Security Tamper-Evident Label", 0.85, 50000, 10000, 20000, False),
            ("CAT-PACK", "PALLET-COMPOSITE-HD", "Heavy-Duty Recycled Polymer Export Pallet", 38.00, 800, 150, 300, False),
            ("CAT-PACK", "CORNER-GUARD-ABS", "Reinforced Edge & Corner Shipping Protector", 0.60, 20000, 4000, 8000, False),
            ("CAT-PACK", "STRAP-POLY-HIGH-TEN", "High-Tensile Polyester Strapping Roll 1000m", 45.00, 500, 100, 200, False),
        ]

        products = []
        for cat_code, sku, name, cost, target_inv, safety, reorder, is_crit in products_info:
            p = Product(
                sku=sku,
                name=name,
                category_id=cat_map[cat_code].id,
                standard_cost=cost,
                target_inventory=target_inv,
                safety_stock_units=safety,
                reorder_point_units=reorder,
                is_critical=is_crit,
                unit_of_measure="EA",
            )
            products.append(p)
        session.add_all(products)
        await session.flush()
        prod_map = {p.sku: p for p in products}

        # 5. Suppliers (22 diverse realistic suppliers with distinct profiles)
        suppliers_data = [
            # Strategic High-Capacity Tier 1
            ("SUP-001", "Apex Semiconductor Corp", SupplierTier.STRATEGIC, "Taiwan", "APAC", "USD", "Net 45", 15.0, 92.0, 18.0, 96.5, 98.2, 85.0, 12, 4, 150000, 60000, 250, True),
            ("SUP-002", "Titan Foundry International", SupplierTier.STRATEGIC, "South Korea", "APAC", "USD", "Net 60", 18.0, 88.0, 20.0, 94.0, 97.5, 82.0, 16, 6, 200000, 80000, 500, True),
            ("SUP-003", "Lumina Photonics GmbH", SupplierTier.STRATEGIC, "Germany", "EMEA", "EUR", "Net 30", 8.0, 95.0, 5.0, 98.0, 99.1, 92.0, 10, 3, 40000, 15000, 50, True),
            ("SUP-004", "Valo Energy Systems", SupplierTier.STRATEGIC, "United States", "NA", "USD", "Net 30", 10.0, 90.0, 8.0, 95.0, 97.0, 88.0, 14, 5, 80000, 30000, 100, True),
            
            # Preferred Tier 2
            ("SUP-005", "Precision Components Corp", SupplierTier.PREFERRED, "United States", "NA", "USD", "Net 30", 12.0, 86.0, 10.0, 93.0, 96.0, 80.0, 14, 5, 50000, 20000, 100, False),
            ("SUP-006", "Nexus Materials Ltd", SupplierTier.PREFERRED, "Japan", "APAC", "USD", "Net 30", 14.0, 91.0, 12.0, 95.5, 98.0, 89.0, 18, 7, 75000, 25000, 200, False),
            ("SUP-007", "Baltic Alloy Technologies", SupplierTier.PREFERRED, "Estonia", "EMEA", "EUR", "Net 45", 16.0, 84.0, 15.0, 91.0, 95.0, 78.0, 20, 8, 60000, 22000, 150, False),
            ("SUP-008", "Pacific Tech Dynamics", SupplierTier.PREFERRED, "Singapore", "APAC", "USD", "Net 30", 11.0, 89.0, 9.0, 96.0, 97.0, 86.0, 12, 4, 90000, 35000, 200, False),
            
            # Low-Cost / Higher Risk / High Capacity (Prime candidate for price shock & disruption scenarios)
            ("SUP-009", "Shenzhen Rapid Silicon", SupplierTier.STANDARD, "China", "APAC", "USD", "Net 15", 38.0, 72.0, 35.0, 86.0, 91.0, 65.0, 22, 10, 250000, 120000, 1000, False),
            ("SUP-010", "Guangdong Precision Forge", SupplierTier.STANDARD, "China", "APAC", "USD", "Net 30", 35.0, 75.0, 32.0, 88.0, 92.5, 68.0, 20, 8, 180000, 70000, 500, False),
            ("SUP-011", "Vietnam Electro-Assembly", SupplierTier.STANDARD, "Vietnam", "APAC", "USD", "Net 30", 28.0, 78.0, 25.0, 89.0, 93.0, 72.0, 18, 7, 110000, 45000, 300, False),
            ("SUP-012", "Gujarat Fasteners & Alloys", SupplierTier.STANDARD, "India", "APAC", "USD", "Net 45", 26.0, 80.0, 22.0, 87.5, 92.0, 74.0, 25, 10, 160000, 65000, 500, False),
            ("SUP-013", "Siam Battery Tech", SupplierTier.STANDARD, "Thailand", "APAC", "USD", "Net 30", 29.0, 76.0, 24.0, 88.5, 93.5, 70.0, 21, 9, 95000, 38000, 250, False),
            ("SUP-014", "Penang Microdevices", SupplierTier.STANDARD, "Malaysia", "APAC", "USD", "Net 30", 22.0, 82.0, 18.0, 92.0, 95.0, 77.0, 16, 6, 85000, 32000, 200, False),

            # Specialized / Backup / Agile High Cost
            ("SUP-015", "Bavaria Machining Werk", SupplierTier.BACKUP, "Germany", "EMEA", "EUR", "Net 30", 9.0, 96.0, 4.0, 98.5, 99.5, 94.0, 8, 2, 25000, 12000, 20, False),
            ("SUP-016", "Alpine Sensorik AG", SupplierTier.BACKUP, "Switzerland", "EMEA", "EUR", "Net 30", 7.0, 98.0, 3.0, 99.0, 99.8, 96.0, 7, 2, 20000, 10000, 10, False),
            ("SUP-017", "Nordic Power Cells AB", SupplierTier.BACKUP, "Sweden", "EMEA", "EUR", "Net 30", 8.0, 94.0, 4.0, 97.0, 98.5, 95.0, 9, 3, 30000, 15000, 50, False),
            ("SUP-018", "Austin Advanced Foundry", SupplierTier.BACKUP, "United States", "NA", "USD", "Net 30", 11.0, 91.0, 6.0, 96.0, 97.8, 87.0, 10, 3, 45000, 20000, 50, False),
            
            # Packaging & Ancillary Partners
            ("SUP-019", "PackTech Global Solutions", SupplierTier.STANDARD, "United States", "NA", "USD", "Net 30", 12.0, 88.0, 8.0, 95.0, 96.5, 82.0, 7, 2, 100000, 45000, 100, False),
            ("SUP-020", "EuroPack Containers BV", SupplierTier.STANDARD, "Netherlands", "EMEA", "EUR", "Net 30", 10.0, 90.0, 6.0, 96.0, 97.0, 88.0, 8, 3, 80000, 35000, 100, False),
            ("SUP-021", "AsiaShield Packaging", SupplierTier.STANDARD, "China", "APAC", "USD", "Net 30", 30.0, 75.0, 28.0, 90.0, 93.0, 70.0, 14, 5, 200000, 90000, 500, False),
            ("SUP-022", "Orion Precision Logistics", SupplierTier.PREFERRED, "United States", "NA", "USD", "Net 30", 14.0, 87.0, 10.0, 94.0, 96.0, 81.0, 5, 2, 50000, 25000, 50, False),
        ]

        suppliers = []
        for (
            code, name, tier, country, region, curr, terms,
            risk_sc, fin_sc, geo_sc, rel_sc, qual_sc, esg_sc,
            avg_lt, exp_lt, max_cap, avail_cap, moq, single_src
        ) in suppliers_data:
            s = Supplier(
                code=code,
                name=name,
                tier=tier,
                status=SupplierStatus.ACTIVE,
                contact_email=f"contact@{code.lower()}.com",
                contact_phone="+1-800-555-" + str(random.randint(1000, 9999)),
                country=country,
                region=region,
                currency=curr,
                payment_terms=terms,
            )
            profile = SupplierProfile(
                supplier=s,
                overall_risk_score=risk_sc,
                financial_health_score=fin_sc,
                geopolitical_risk_score=geo_sc,
                operational_reliability=rel_sc,
                quality_score=qual_sc,
                esg_score=esg_sc,
                average_lead_time_days=avg_lt,
                expedited_lead_time_days=exp_lt,
                max_monthly_capacity_units=max_cap,
                available_monthly_capacity_units=avail_cap,
                min_order_quantity=moq,
                is_single_source_capable=single_src,
                iso_certified=True,
                summary_notes=f"Tier {tier.value} strategic vendor operating out of {country} ({region}).",
            )
            s.profile = profile
            suppliers.append(s)
        session.add_all(suppliers)
        await session.flush()
        sup_map = {s.code: s for s in suppliers}

        # 6. Supplier Prices & Product Matrix
        # Ensure each product has 2 to 4 eligible suppliers (providing realistic trade-offs between cost, lead time, and risk)
        supplier_prices = []
        today = date.today()
        effective_start = today - timedelta(days=180)

        for prod in products:
            # Pick 2-4 candidate suppliers appropriate for category
            if prod.category_id == cat_map["CAT-SEMI"].id:
                candidates = ["SUP-001", "SUP-002", "SUP-009", "SUP-014", "SUP-018"]
            elif prod.category_id == cat_map["CAT-BATT"].id:
                candidates = ["SUP-004", "SUP-013", "SUP-017", "SUP-006"]
            elif prod.category_id == cat_map["CAT-MECH"].id:
                candidates = ["SUP-005", "SUP-007", "SUP-010", "SUP-012", "SUP-015"]
            elif prod.category_id == cat_map["CAT-PASS"].id:
                candidates = ["SUP-003", "SUP-006", "SUP-008", "SUP-016", "SUP-009"]
            else: # CAT-PACK
                candidates = ["SUP-019", "SUP-020", "SUP-021", "SUP-022"]

            # Generate structured pricing per candidate
            for idx, sup_code in enumerate(candidates):
                sup = sup_map[sup_code]
                # Pricing variations based on supplier risk & origin
                # High risk / Low cost vs Low risk / High cost
                if sup.profile.overall_risk_score > 30:
                    price_mult = 0.88 + (idx * 0.02) # Discounted
                    lt = sup.profile.average_lead_time_days + 4
                elif sup.profile.overall_risk_score < 12:
                    price_mult = 1.15 + (idx * 0.03) # Premium / Fast
                    lt = max(5, sup.profile.average_lead_time_days - 3)
                else:
                    price_mult = 1.00 + (idx * 0.02)
                    lt = sup.profile.average_lead_time_days

                sp = SupplierPrice(
                    supplier_id=sup.id,
                    product_id=prod.id,
                    unit_price=round(prod.standard_cost * price_mult, 2),
                    currency=sup.currency,
                    min_quantity=sup.profile.min_order_quantity,
                    lead_time_days=lt,
                    effective_from=effective_start,
                    is_active=True,
                )
                supplier_prices.append(sp)

        session.add_all(supplier_prices)
        await session.flush()

        # 7. Inventory & Locations Balance
        inventories = []
        for prod in products:
            inv = Inventory(
                product_id=prod.id,
                location_id=loc_map["LOC-WH-NA01"].id,
                quantity_on_hand=int(prod.target_inventory * 0.85),
                quantity_reserved=int(prod.target_inventory * 0.15),
                quantity_on_order=int(prod.reorder_point_units * 1.5),
                available_quantity=int(prod.target_inventory * 0.70),
                reorder_point=prod.reorder_point_units,
                safety_stock=prod.safety_stock_units,
                max_stock_level=prod.target_inventory * 2,
                days_of_supply=32.5,
                inventory_holding_cost_annual_pct=18.0,
            )
            inventories.append(inv)
        session.add_all(inventories)
        await session.flush()

        # 8. Demand History (90 days per product)
        demand_history_records = []
        for prod in products:
            base_daily = max(10, prod.target_inventory // 30)
            for day_idx in range(90, 0, -1):
                rec_date = today - timedelta(days=day_idx)
                # Add realistic weekly cycle and noise
                weekday_factor = 1.2 if rec_date.weekday() < 5 else 0.4
                noise = random.uniform(0.85, 1.15)
                daily_demand = int(base_daily * weekday_factor * noise)
                
                dh = DemandHistory(
                    product_id=prod.id,
                    date=rec_date,
                    quantity_demanded=daily_demand,
                    quantity_fulfilled=daily_demand,
                    lost_sales_quantity=0,
                    customer_segment="Enterprise OEM",
                )
                demand_history_records.append(dh)
        session.add_all(demand_history_records)
        await session.flush()

        # 9. Active Purchase Orders & Contracts
        contracts = []
        for s in suppliers[:8]:
            c = Contract(
                contract_number=f"CTR-2026-{s.code}",
                supplier_id=s.id,
                title=f"Master Supply Agreement 2026 - {s.name}",
                status=ContractStatus.ACTIVE,
                start_date=today - timedelta(days=120),
                end_date=today + timedelta(days=245),
                total_committed_value=750000.0,
                currency=s.currency,
                min_volume_commitment=10000.0,
                auto_renew=True,
                penalty_clause_summary="1.5% penalty per week of unexcused delivery delay.",
            )
            contracts.append(c)
        session.add_all(contracts)
        await session.flush()

        # Generate 15 Open Purchase Orders
        purchase_orders = []
        for i in range(1, 16):
            target_sup = suppliers[i % len(suppliers)]
            po = PurchaseOrder(
                po_number=f"PO-2026-{1000 + i}",
                supplier_id=target_sup.id,
                status=OrderStatus.IN_TRANSIT if i % 2 == 0 else OrderStatus.SUBMITTED,
                order_date=today - timedelta(days=random.randint(3, 20)),
                expected_delivery_date=today + timedelta(days=random.randint(5, 25)),
                destination_location_id=loc_map["LOC-WH-NA01"].id,
                currency=target_sup.currency,
                total_amount=0.0,
                notes="Standard production supply order.",
            )
            # Add 2 items per PO
            selected_prods = random.sample(products, 2)
            total_val = 0.0
            for sprod in selected_prods:
                qty = random.randint(200, 1500)
                unit_pr = sprod.standard_cost
                item_tot = qty * unit_pr
                total_val += item_tot
                po_item = PurchaseOrderItem(
                    order=po,
                    product_id=sprod.id,
                    quantity_ordered=qty,
                    quantity_received=0,
                    unit_price=unit_pr,
                    total_price=item_tot,
                )
                po.items.append(po_item)
            po.total_amount = total_val
            purchase_orders.append(po)
        session.add_all(purchase_orders)
        await session.flush()

        # 10. External Risk Signals & Baseline Risk Events
        signals_data = [
            ("Weather / Natural", "TYPHOON_WARNING", "Super Typhoon Approaching South China Sea & Taiwan Strait", {"wind_speed_knots": 130, "expected_impact_ports": ["Kaohsiung", "Shenzhen", "Hong Kong"]}, 0.94, "Taiwan", "Kaohsiung"),
            ("Port / Logistics", "PORT_CONGESTION", "Container Berthing Delays Surpassing 6 Days at Port of Los Angeles", {"vessels_at_anchor": 18, "avg_wait_hours": 142}, 0.88, "United States", "Los Angeles"),
            ("Market / Commodity", "RAW_MATERIAL_SURGE", "Global Lithium Carbonate Spot Price Jumps 14.8% on Export Quotas", {"material": "Lithium Carbonate", "price_change_pct": 14.8}, 0.95, "Global", None),
            ("News / Geopolitical", "REGULATORY_RESTRICTION", "New Environmental Energy Tariffs Imposed on Southeast Asia Imports", {"tariff_increase_pct": 8.5}, 0.82, "Vietnam", None),
        ]
        external_signals = [
            ExternalSignal(
                source=src,
                signal_type=stype,
                headline=hd,
                raw_payload=payload,
                confidence=conf,
                country=country,
                port_or_region=region,
                is_processed=True,
            )
            for src, stype, hd, payload, conf, country, region in signals_data
        ]
        session.add_all(external_signals)

        # Baseline Risk Events
        sample_risk_event = RiskEvent(
            title="Single-Source Concentration Exposure in Automotive Microcontrollers",
            category=RiskCategory.SINGLE_SOURCE_CONCENTRATION,
            severity=RiskSeverity.HIGH,
            status=RiskStatus.DETECTED,
            probability_score=0.75,
            impact_score=78.0,
            composite_risk_score=72.5,
            supplier_id=sup_map["SUP-001"].id,
            product_id=prod_map["MCU-32X-PRO"].id,
            description="82% of MCU-32X-PRO annual volume is allocated to Apex Semiconductor Corp (SUP-001). Exceeds single-supplier threshold (65%).",
            root_cause_explanation="Historical supplier consolidation and preferential volume rebate terms created high supplier lock-in.",
            affected_entities={"supplier_code": "SUP-001", "product_sku": "MCU-32X-PRO", "allocation_pct": 82.0},
        )
        session.add(sample_risk_event)

        # 11. Core Governance Policies
        policies_data = [
            ("POL-MAX-ALLOC", "Maximum Single Supplier Allocation", PolicyType.MAX_SUPPLIER_ALLOCATION, PolicyEnforcementLevel.MANDATORY, 65.0, "PERCENT", "No single supplier may be allocated more than 65% of volume for critical components.", "allocation_pct <= 65.0", {"applies_to_critical_only": True}),
            ("POL-SPEND-LIMIT", "Procurement Value Autonomous Execution Limit", PolicyType.PROCUREMENT_VALUE_THRESHOLD, PolicyEnforcementLevel.WARNING, 150000.0, "USD", "Purchase adjustments or re-allocations exceeding $150,000 require Human Approver signoff.", "procurement_value <= 150000.0", {}),
            ("POL-MIN-DIV", "Minimum Supplier Diversity on Critical SKUs", PolicyType.MIN_SUPPLIER_DIVERSITY, PolicyEnforcementLevel.MANDATORY, 2.0, "COUNT", "All critical components must maintain at least 2 active qualified suppliers in the network.", "active_suppliers_count >= 2", {}),
            ("POL-MAX-RISK", "Maximum Acceptable Supplier Composite Risk", PolicyType.MAX_ACCEPTABLE_RISK, PolicyEnforcementLevel.MANDATORY, 70.0, "SCORE", "Suppliers with risk scores above 70 cannot receive primary allocations without executive override.", "supplier_risk_score <= 70.0", {}),
            ("POL-AUTO-EXEC", "Autonomous Execution Eligibility Threshold", PolicyType.AUTO_EXECUTION_ELIGIBILITY, PolicyEnforcementLevel.MANDATORY, 25000.0, "USD", "Recommendations under $25k with risk reduction > 10% can execute automatically.", "cost_delta <= 25000.0 and risk_reduction >= 10.0", {}),
        ]
        policies = [
            Policy(
                code=pcode,
                name=pname,
                policy_type=ptype,
                enforcement_level=penf,
                threshold_value=thresh,
                threshold_unit=tunit,
                description=desc,
                rule_logic_expression=rule,
                parameters=params,
                is_active=True,
            )
            for pcode, pname, ptype, penf, thresh, tunit, desc, rule, params in policies_data
        ]
        session.add_all(policies)

        # 12. Initial Audit Log Entry
        init_audit = AuditLog(
            action=AuditAction.EVENT_RECEIVED,
            actor_type="SYSTEM",
            entity_type="SYSTEM_BOOTSTRAP",
            entity_id="SEED_V1",
            summary="RECONCILE Platform Database Seeded with 22 Suppliers, 55 Products, Demand History & Policies.",
            metadata_json={"suppliers_count": len(suppliers), "products_count": len(products), "categories_count": len(categories)},
        )
        session.add(init_audit)

        await session.commit()
        print(f"Successfully seeded RECONCILE database with {len(suppliers)} suppliers, {len(products)} products, {len(categories)} categories, {len(purchase_orders)} POs, and {len(policies)} governance policies.")


if __name__ == "__main__":
    asyncio.run(seed_database())
