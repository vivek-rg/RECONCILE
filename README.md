# RECONCILE

> **Autonomous Enterprise ERP, B2B Procurement Intelligence, Policy-Governed Decision Infrastructure, and Multi-Agent Commercial Negotiation Platform.**

[![Architecture](https://img.shields.io/badge/Architecture-Enterprise--Grade%20ERP-blue?style=flat-square)](.)
[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.10+-009688?style=flat-square&logo=fastapi)](.)
[![Frontend](https://img.shields.io/badge/Frontend-React%2019%20%7C%20TypeScript%20%7C%20Vite%208-61dafb?style=flat-square&logo=react)](.)
[![Database](https://img.shields.io/badge/Database-PostgreSQL%20%7C%20Supabase-336791?style=flat-square&logo=postgresql)](.)
[![Optimization](https://img.shields.io/badge/Optimization-Google%20OR--Tools%20%28MILP%29-F9AB00?style=flat-square)](.)
[![Currency](https://img.shields.io/badge/Currency-Indian%20Rupees%20%28%E2%82%B9%29-green?style=flat-square)](.)
[![Test Suite](https://img.shields.io/badge/Tests-Passing%20100%25-brightgreen?style=flat-square)](.)

---

## Table of Contents

1. [Executive Overview & Product Vision](#1-executive-overview--product-vision)
2. [Core Architecture & Dual-Engine Foundation](#2-core-architecture--dual-engine-foundation)
3. [Canonical Procurement Data Model & Currency Standard](#3-canonical-procurement-data-model--currency-standard)
4. [Complete Codebase File Map & Directory Index](#4-complete-codebase-file-map--directory-index)
5. [User Interface Reference: Views, Cards & Workspaces](#5-user-interface-reference-views-cards--workspaces)
6. [Data Lineage & Authoritative KPI Metrics Map](#6-data-lineage--authoritative-kpi-metrics-map)
7. [Domestic Indian Logistics & Location-Aware Sourcing](#7-domestic-indian-logistics--location-aware-sourcing)
8. [Multi-Agent Commercial Negotiation Engine](#8-multi-agent-commercial-negotiation-engine)
9. [Automated Test Suite & Verification Results](#9-automated-test-suite--verification-results)
10. [Setup & Running Locally](#10-setup--running-locally)

---

## 1. Executive Overview & Product Vision

**RECONCILE** transforms traditional, static procurement dashboards into a **functional, data-driven Enterprise Resource Planning (ERP) and Autonomous Sourcing Operating System**. 

Engineered specifically for high-velocity hardware manufacturing (consumer electronics, smartphones, semiconductors, automotive electronics), RECONCILE bridges the gap between high-level executive decision-making and operational execution. It connects every dashboard KPI, category slice, and supplier ranking directly to authoritative database records (Purchase Orders, master supply agreements, supplier catalogs, logistics shipments, and financial invoices).

### The Core Problem in Enterprise Procurement
1. **Static, Disconnected Dashboards**: Legacy systems provide vanity metrics with zero data lineage. Buyers cannot answer: *What do we buy? Who supplies it? What was contracted vs quoted vs ordered vs paid? How much was received?*
2. **Uncontrolled LLM Hallucinations**: Generative AI tools frequently invent numbers, drift on tax and logistics rates, and accidentally leak confidential vendor margin floors or internal reservation ceilings.
3. **Currency Inconsistencies**: Mixing USD and INR without explicit conversion rates distorts company-wide commitments and invalidates audit trails.
4. **Lack of Decision Traceability**: Sourcing recommendations rarely show why an alternative supplier was selected or whether comparison savings are potential, approved, or physically realized.

### How RECONCILE Solves This
- **100% Authoritative Data Traceability**: Every metric on the dashboard features interactive audit drill-down drawers exposing exact calculation formulas, underlying database tables, record timestamps, and contributing transaction line-items.
- **Canonical Indian Rupee (₹) Financial Integrity**: All monetary values are strictly computed and displayed in INR with consistent Indian number formatting (Lakhs `L` and Crores `Cr`), 2-decimal precision, and decimal-safe arithmetic.
- **Three-Layer Component Sourcing**: Clear separation between (1) Existing Business Relationships & Active Contracts, (2) Current Market Alternative Quotes with Landed Cost, and (3) Policy-Governed Recommendations.
- **Deterministic Math + Probabilistic Reasoning**: Mathematical optimization (Google OR-Tools MILP, MCDA scoring, Haversine logistics) is executed in deterministic Python and PostgreSQL. LLMs are restricted to explanation synthesis, semantic search, and human communication.

---

## 2. Core Architecture & Dual-Engine Foundation

```
                                      RECONCILE ARCHITECTURE
   
   ┌────────────────────────────────────────────────────────────────────────────────────────┐
   │                       ENTERPRISE FRONTEND (React 19 + TypeScript + Vite 8)             │
   │  ┌───────────────────────┐  ┌───────────────────────┐  ┌────────────────────────────┐  │
   │  │ Executive ERP Console │  │  Component Sourcing   │  │ AI Negotiation Command Ctr │  │
   │  └───────────────────────┘  └───────────────────────┘  └────────────────────────────┘  │
   │  ┌───────────────────────┐  ┌───────────────────────┐  ┌────────────────────────────┐  │
   │  │ Spend & Risk Analytics│  │ Company & Policy Ctr  │  │ 4-Way Reconcile & Audit    │  │
   │  └───────────────────────┘  └───────────────────────┘  └────────────────────────────┘  │
   └───────────────────────────────────────────┬────────────────────────────────────────────┘
                                               │ JSON REST API / JWT Auth (Bearer)
   ┌───────────────────────────────────────────▼────────────────────────────────────────────┐
   │                          FASTAPI ENTERPRISE GATEWAY & CONTROLLERS                      │
   │  • Tenant Isolation & Role-Based Access Control (Buyer Lead, Procurement Mgr, Seller) │
   │  • Authoritative Calculation Services & Cryptographic Provenance Signatures             │
   └───────────────────┬────────────────────────────────────────────────┬───────────────────┘
                       │                                                │
   ┌───────────────────▼─────────────────────┐    ┌─────────────────────▼───────────────────┐
   │    DETERMINISTIC EXECUTION ENGINES      │    │     PROBABILISTIC REASONING LAYER       │
   │  • Pricing Engine (Tiers, Freight, GST) │    │  • Multi-Provider LLM Router (Groq API) │
   │  • MCDA Sensitivity Ranking Engine      │    │  • Multi-Key Resilience (Key 1 -> 2 -> 3)│
   │  • Google OR-Tools MILP Allocator       │    │  • Grounded Explanations (No Math Gen)  │
   │  • Indian Logistics Engine (Haversine)  │    │  • Seller Agent Counteroffer Generation │
   │  • Policy-as-Code Engine (v1.4)         │    │  • Adversarial Prompt Defense Sanitize  │
   │  • 4-Way Commercial Match Engine        │    └─────────────────────────────────────────┘
   └───────────────────┬─────────────────────┘
                       │
   ┌───────────────────▼────────────────────────────────────────────────────────────────────┐
   │                     POSTGRESQL / SUPABASE ENTERPRISE DATA PLATFORM                     │
   │  • Authoritative Tables: organizations, components, supplier_profiles, contracts,      │
   │    enterprise_purchase_orders, shipments, financial_reconciliation_records            │
   │  • Row-Level Security (RLS) & Cryptographic Audit Event Ledger (negotiation_events)    │
   └────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Canonical Procurement Data Model & Currency Standard

### Commercial Price Distinction Hierarchy
RECONCILE enforces a strict mathematical distinction between commercial values. They are never treated as interchangeable:

| Commercial Price Type | Definition | Authoritative Source Table |
|---|---|---|
| **Catalog Base Price** | List unit price published by a supplier in their active catalog. | `supplier_catalog_items.unit_price` |
| **Initial Supplier Quote** | Price quoted in formal response to an RFQ broadcast. | `quotations.unit_price` |
| **Negotiated Current Offer** | Stepped offer exchanged between buyer and seller agents during negotiation. | `negotiations.current_offered_price` |
| **Approved Contract Price** | Binding commercial rate established in an executed Master Supply Agreement. | `enterprise_contracts.contracted_unit_price` |
| **Purchase Order Price** | Legal commitment price recorded on an issued purchase order. | `enterprise_purchase_orders.unit_price` |
| **Invoiced Price** | Commercial rate billed by supplier on delivery invoice. | `financial_reconciliation_records.actual_invoiced_amount` |
| **Paid Reconciled Amount** | Audited financial spend verified through 4-way matching. | `financial_reconciliation_records` (status = `reconciled`) |
| **Estimated Landed Unit Cost** | Base price + volume discount + road logistics + transit insurance + 18% GST. | Computed via `PricingCalculationEngine` in INR |

### Historical Commercial Fact Preservation
A supplier updating their catalog price or negotiating a new deal **never** overwrites historical purchase orders. Historical orders retain their recorded transaction prices, creating an immutable commercial audit trail.

### Currency Standard: Indian Rupees (₹)
- Every monetary calculation throughout RECONCILE operates strictly in **INR (₹)**.
- Large numbers follow the Indian numbering system:
  - $\ge ₹1,00,00,000$: Formatted as **₹X.XX Cr** (Crores).
  - $\ge ₹1,00,000$: Formatted as **₹X.XX L** (Lakhs).
  - Standard format: `₹X,XX,XXX.XX` with two decimal places.
- Foreign currency imports must specify explicit exchange rates; otherwise, they are excluded from INR totals.

---

## 4. Complete Codebase File Map & Directory Index

### Backend Architecture (`backend/`)

```
backend/
├── app/
│   ├── api/                                      # FastAPI REST Route Controllers
│   │   ├── routes_auth.py                        # JWT authentication, login, role scopes, demo accounts
│   │   ├── routes_company_control_center.py      # Company profile, delivery locations, procurement policies
│   │   ├── routes_component_sourcing.py          # 3-layer component sourcing, MCDA recommendations, 14-section reports
│   │   ├── routes_contracts_pos.py               # Enterprise contracts, blanket orders, purchase order lifecycle
│   │   ├── routes_copilot_bulk.py                # AI copilot search & bulk CSV bill-of-materials import preview
│   │   ├── routes_dashboard.py                   # Executive ERP metrics, KPI drilldown auditability, Component Purchasing Overview
│   │   ├── routes_disruption_monitoring.py       # Live telemetry, port/weather risk scanning, alert lifecycle
│   │   ├── routes_india_sourcing_logistics.py    # Domestic Indian logistics calculator, freight index, route estimation
│   │   ├── routes_intelligence_reports.py        # Auditable intelligence reports, HHI concentration, savings classification
│   │   ├── routes_negotiation_campaigns.py       # 4-stage multi-agent negotiation center, stepping, award approval
│   │   └── routes_supplier_scorecard.py          # Supplier performance scorecards, SLA tracking, MCDA weights
│   ├── config.py                                 # Environment settings, Supabase URLs, Groq keys, LLM failover
│   ├── db/
│   │   └── session.py                            # Async and sync SQLAlchemy session engines for Supabase PostgreSQL
│   ├── main.py                                   # FastAPI application initialization, CORS, global exception handlers
│   ├── models/
│   │   ├── disruption_alert.py                   # SupplierDisruptionAlert, MonitoringSourceConfig models
│   │   └── enterprise.py                         # Complete enterprise schema: Organizations, Components, Contracts, POs, Shipments
│   ├── schemas/                                  # Pydantic request and response schemas
│   │   ├── audit.py                              # Audit logging and dashboard summary schemas
│   │   ├── intelligence.py                       # Component intelligence and sourcing schemas
│   │   └── rfq.py                                # RFQ broadcasting and quotation schemas
│   └── services/                                 # Deterministic Core Business Logic Engines
│       ├── groq_provider.py                      # Multi-key rotation Groq client for low-latency LLM inference
│       ├── indian_logistics_service.py           # Haversine distance, domestic highway transit times, road freight tariffs
│       ├── intelligence_reports_service.py       # Deterministic report generation: sourcing, risk, spend, savings
│       ├── or_tools_allocator.py                 # Google OR-Tools Mixed-Integer Linear Programming (MILP) allocator
│       ├── pricing_calculation_engine.py         # Decimal-safe landed cost, volume tier brackets, packaging, GST
│       ├── seller_agent_policy_engine.py         # Supplier agent margin defense, reservation price floors, step negotiation
│       └── supplier_scorecard_engine.py          # Empirical OTIF, quality rejection rates, MCDA priority recalculation
├── seed/
│   ├── seed_enterprise_data.py                   # Base enterprise components, suppliers, RFQs, and demo users
│   └── seed_phase10_erp_baseline.py              # Authoritative ERP baseline: multi-quarter POs, contracts, shipments, reconciliations
└── tests/                                        # Pytest Automated Test Suite
    ├── test_company_control_center.py            # Organization settings, delivery locations, policy governance tests
    ├── test_component_sourcing.py                # 3-layer component sourcing and MCDA recommendation tests
    ├── test_disruption_monitoring.py             # Disruption alerts, KPI aggregation, lifecycle transition tests
    ├── test_enterprise_expansion.py              # Pricing engine, landed cost, MCDA weight recalculation tests
    ├── test_enterprise_hardening.py              # Tenant isolation, idempotency, role-based access tests
    ├── test_enterprise_platform.py               # Core data platform and enterprise schema verification
    ├── test_enterprise_suite.py                  # End-to-end enterprise procurement suite integration tests
    ├── test_india_sourcing_logistics.py          # Haversine calculation, hub resolution, freight estimation tests
    ├── test_intelligence_reports.py              # Report generation, HHI index, savings classification tests
    ├── test_negotiation_campaigns.py             # Multi-agent negotiation, round stepping, and deal award tests
    ├── test_negotiation_hardening.py             # Negotiation state machine protection, duplicate PO prevention tests
    └── test_phase10_erp_dashboard.py             # Phase 10 Authoritative ERP Dashboard & Component Sourcing test suite
```

### Frontend Architecture (`frontend/src/`)

```
frontend/src/
├── api/
│   └── client.ts                                 # Typed API client interfacing with all FastAPI backend endpoints
├── components/
│   ├── Header.tsx                                # Executive header: active user, organization badge, demo switcher
│   ├── InfoTooltip.tsx                           # Auditable formula and data provenance popover tooltips
│   ├── Navigation.tsx                            # Top navigation controls and session status indicators
│   └── Sidebar.tsx                               # Enterprise navigation sidebar with live badges and tab routing
├── types/
│   └── index.ts                                  # Complete TypeScript definitions for all ERP, PO, Contract, and Sourcing entities
├── views/
│   ├── CompanyPoliciesView.tsx                   # Corporate Control Center: delivery locations, policy rules, governance
│   ├── ComponentIntelligenceView.tsx             # Component Sourcing Workspace: 3 commercial layers, location logistics, RFQs
│   ├── DashboardView.tsx                         # Executive ERP Dashboard: KPI strip, Component Purchasing Overview, Spend Donut
│   ├── DisruptionIntelligenceView.tsx            # Disruption Monitoring Center: port congestion, weather alerts, risk exposure
│   ├── IntelligenceReportsView.tsx               # Auditable Reports Center: Sourcing, Risk, Spend, Negotiation performance
│   └── NegotiationCenterView.tsx                 # AI Negotiation Command Center: 4-stage workflow, agent stepping, presentation mode
├── App.tsx                                       # Root application container, state management, modal controllers
├── main.tsx                                      # React 19 entrypoint mounting into DOM
└── index.css                                     # TailwindCSS styling and enterprise light theme design tokens
```

### Database Migrations (`supabase/migrations/`)

```
supabase/migrations/
├── 20260919000001_initial_enterprise_schema.sql             # Base enterprise tables: organizations, users, components, suppliers
├── 20260919000002_enterprise_procurement_suite.sql          # RFQs, quotations, contracts, POs, decision ledger, audit outbox
├── 20260919000003_enterprise_transformation_suite.sql       # Supplier scorecards, performance records, priority weights
├── 20260919000004_approval_requests_updated_at.sql          # Timestamp triggers and approval request status constraints
├── 20260919000005_phase1_phase2_sourcing_and_negotiation.sql # Sourcing reports, buyer shortlists, negotiation campaigns
├── 20260919000006_phase4_disruption_intelligence.sql        # Supplier disruption alerts, monitoring sources, risk exposure
└── 20260919000007_negotiation_reliability_and_events.sql    # Event ledger, pause states, tenant isolation RLS policies
```

---

## 5. User Interface Reference: Views, Cards & Workspaces

### A. Executive ERP Dashboard (`DashboardView.tsx`)

The dashboard serves as the central operational command center for executive leadership and procurement heads.

#### 1. Global Controls Header
- **Live DB Provenance Badge**: Indicates all figures are real-time aggregations from Supabase PostgreSQL.
- **Reporting Period Selector**: Filter by `Apr 2025 – Jun 2025 (Q2)`, `Jan 2025 – Mar 2025 (Q1)`, `Oct 2024 – Dec 2024 (Q4)`, `Full Year 2025`, or `All Periods`.
- **Category Filter**: Filter all dashboard cards and tables by component category (Display, RAM, Processor, Camera, Battery, Storage, Sensors).
- **Instant Refresh Button**: Re-ingests live records from database without reloading the page.

#### 2. Company-Wide KPI Strip
Interactive cards displaying vital financial and operational metrics in Indian Rupees (₹). **Every card is clickable to open an authoritative audit drill-down drawer.**

| Card Title | Metric Displayed | Info Tooltip / Formula | Drilldown Action |
|---|---|---|---|
| **Total Procurement Spend** | `₹X.XX Cr` or `₹X.XX L` + % trend vs prior period | $\sum(\text{Quantity} \times \text{Unit Price})$ across all POs in period | Opens full audit ledger of contributing PO line items. |
| **Open Purchase Order Value** | Committed value on active orders | $\sum(\text{PO Amount})$ for POs in `approved`, `acknowledged`, `in_transit` | Exposes pending shipments and outstanding deliveries. |
| **Reconciled / Audited Spend** | Spend verified via 4-way matching | $\sum(\text{Invoiced Amount})$ from reconciled records with zero variance | Audits matched Quotations, POs, Shipments, and Invoices. |
| **Delivered / Inventory Value** | Physical goods received at factory | $\sum(\text{PO Amount})$ for POs with status = `delivered` (GRN verified) | Shows received stock at manufacturing hubs. |

#### 3. Secondary Operational Metric Ribbon
- **Active RFQs**: Displays open solicitations count and quotes received; links to RFQ workspace.
- **AI Autonomous Negotiations**: Real-time count of active multi-agent negotiation sessions.
- **Suppliers Below 95% SLA**: Count of suppliers with reliability or quality dropping below threshold; links to Scorecards.
- **Pending Executive Approvals**: Count of high-value POs or contracts awaiting executive sign-off.

#### 4. Component Purchasing & Supplier Allocation Table
**Mandatory Enterprise Overview Table** answering what the company buys and from whom:
- **Columns**:
  1. *Component & Specification*: SKU, name, technical specs (e.g., `6.7-inch 120Hz AMOLED`).
  2. *Category*: Display, RAM, Camera, Processor, etc.
  3. *Contracted Supplier*: Approved partner under master agreement (e.g., `VisionTech OLED Solutions`) or `"Not yet contracted"`.
  4. *Contract Status*: `Active Contract`, `Expiring Soon`, or `Procured`.
  5. *Purchased Quantity*: Total volume ordered across historical POs.
  6. *Received Quantity*: Physical units inspected and accepted into factory inventory.
  7. *Outstanding Quantity*: Remaining commitment under contract or unfulfilled order volume.
  8. *Contracted Unit Price (₹)*: Legally binding unit rate (e.g., `₹820.00`).
  9. *Latest Quoted Market Price (₹)*: Best current alternative quotation from active supplier catalogs.
  10. *Comparison Benchmark*: Competing supplier providing the alternative quote.
  11. *PO Value (₹)*: Cumulative expenditure committed for this component.
  12. *Savings or Premium*: Unit delta and percentage vs contracted baseline.
  13. *Lead Time*: Factory dispatch lead time in days.
- **Click Interaction**: Clicking any component row opens the **Component Commercial 360 Drawer**.

#### 5. Component Commercial 360 Drawer
Deep-dive inspection drawer providing 360-degree commercial context for a single component:
- **Active Contract Card**: Contract number, supplier name, volume commitment, fulfilled units, payment terms, and delivery terms.
- **Purchase Order History Ledger**: Chronological table of all historical POs showing order date, PO number, quantity, unit price, and delivery status.
- **Shipment & Delivery Timeline**: Carrier tracking, dispatch origin, destination facility, and delivery status.
- **Market Sourcing Alternatives**: Qualified competing suppliers offering the component with catalog prices, MOQ, and lead times.

#### 6. Spend Analytics & Category Donut Visualizer
- **Interactive SVG Donut Chart**: Proportional category spend with normalized arc segments strictly summing to 100.0%.
- **Hover & Tooltip**: Displays category spend amount in ₹ and exact percentage share.
- **Table View Toggle**: Flips from chart to structured tabular format for financial precision and accessibility.

#### 7. Supplier Network & Domestic Indian Logistics
- **Network Metrics**: 56 qualified supplier partners across 14 Indian states and 18 industrial manufacturing clusters.
- **Transit Telemetry**: Average road transit time (5.4 days) calculated across domestic transport corridors.
- **Top Display Suppliers Leaderboard**: Empirical MCDA ranking (35% Reliability + 35% Quality + 30% Price).

#### 8. Operational Work Queue
- Derive real-time actionable tasks from application state:
  - High-value purchase approvals requiring executive sign-off.
  - RFQs with completed quotes ready for award evaluation.
  - Suppliers flagged below 95% SLA requiring scorecard inspection.
  - Consignments delayed in transit requiring expediting.

---

### B. Component Sourcing Workspace (`ComponentIntelligenceView.tsx`)

The sourcing intelligence workspace organizes supplier discovery into **three distinct commercial layers**:

#### 1. Layer 1: Existing Business Relationship
- Displays active master supply agreements (`EnterpriseContract`).
- Shows contracted unit price, committed volume, fulfilled volume, and remaining fulfillment balance.
- Summarizes purchase order history and historical purchase prices.

#### 2. Layer 2: Current Market Comparison
- Comprehensive matrix of all qualified suppliers in India offering the component.
- **Location-Aware Landed Cost**: Calculates freight from supplier facility to the selected buyer manufacturing hub.
- Displays catalog price, estimated freight in ₹, effective landed unit cost, transit days, and total delivery lead time.

#### 3. Layer 3: Recommendation & Baseline Analysis
- Compares market quotes against the authoritative baseline:
  $$\text{Potential Unit Savings} = \text{Baseline Price} - \text{Alternative Landed Price}$$
- Clearly indicates whether an alternative represents a cost savings or a cost premium.
- Evaluates supplier capacity, MOQ feasibility, ISO compliance, and quality rating.

#### 4. Destination Hub Selector
Allows instant switching between corporate manufacturing locations:
- *Bengaluru Electronics Manufacturing Hub (Foxconn-Apple Corridor, Devanhalli)*
- *Chennai Logistics Park & Sriperumbudur Hub*
- *Noida Electronics Cluster Hub*
- *Hyderabad Fab City Facility*

Changing the destination hub dynamically updates road distance (km), highway transit times, freight charges in ₹, and overall landed unit cost.

#### 5. 14-Section Authoritative Sourcing Report
Generates an audit-ready, cryptographically hashed executive sourcing report detailing:
1. Executive Summary & Recommended Allocation
2. Technical Specifications & Quality Criteria
3. Destination Hub Logistics & Geographic Routing
4. Candidate Supplier Pool Evaluation
5. MCDA Sensitivity Weightings
6. Cost Breakdown (Base, Logistics, Tax, Landed)
7. Dual-Sourcing Risk Mitigation Strategy
8. Financial Impact & Savings Projections
9. Compliance, RoHS & ISO Certification Audit
10. Terms, Payment Conditions & Delivery Guarantees
11. Environmental & Carbon Footprint Disclosures
12. Supplier Capacity & MOQ Sensitivity
13. Implementation Timeline & Cutover Milestones
14. Cryptographic Provenance Hash & Digital Signatures

---

### C. AI Negotiation Command Center (`NegotiationCenterView.tsx`)

A multi-agent autonomous negotiation workspace where buyer and seller AI agents conduct commercial negotiations under strict human policy boundaries.

#### 1. 4-Stage Autonomous Workflow
1. **Strategy Alignment**: Buyer defines target unit price, reservation price ceiling, and max rounds.
2. **Parallel Agent Execution**: Buyer agent negotiates concurrently with multiple competing seller agents.
3. **MCDA Trade-Off Analysis**: Multi-attribute ranking of counteroffers across cost, delivery speed, and warranty.
4. **Contract Award & PO Generation**: Formal deal award creating binding purchase orders and decision ledger records.

#### 2. Margin Floor & Seller Agent Policy Engine
Seller agents operate with confidential margin floors. The policy engine rejects buyer counteroffers below internal reservation limits, offering realistic stepped concessions while defending profitability.

#### 3. Presentation Mode
Executive presentation view formatted for CPO and CFO review with animated round timelines, deal savings summaries, and risk radar charts.

---

### D. Company & Policies Workspace (`CompanyPoliciesView.tsx`)

Manages corporate procurement governance and logistics network configuration:
- **Corporate Delivery Destinations**: Add, edit, or configure primary factory delivery locations with GPS coordinates and pin codes.
- **Procurement Policy Rules**: Define single-source spend limits, mandatory approval thresholds, and domestic supplier mandates.
- **User Roles & Authorization**: Role-based access control governing Buyer Leads, Procurement Managers, and External Supplier accounts.

---

## 6. Data Lineage & Authoritative KPI Metrics Map

| Metric Displayed | Calculation Method | Underlying Database Tables & Fields | Provenance Classification |
|---|---|---|---|
| **Total Procurement Spend** | $\sum(\text{quantity} \times \text{unit\_price})$ for all POs in period | `enterprise_purchase_orders` (`quantity`, `unit_price`, `buyer_org_id`, `created_at`) | Authoritative DB Ledger |
| **Open PO Value** | $\sum(\text{total\_amount})$ where status $\in$ [`approved`, `in_transit`, `acknowledged`] | `enterprise_purchase_orders` (`total_amount`, `status`) | Authoritative DB Ledger |
| **Delivered Inventory Value** | $\sum(\text{total\_amount})$ where status = `'delivered'` | `enterprise_purchase_orders` (`total_amount`, `status`) | Physical GRN Verified |
| **Reconciled Spend** | $\sum(\text{actual\_invoiced\_amount})$ where status = `'reconciled'` | `financial_reconciliation_records` (`actual_invoiced_amount`, `status`) | 4-Way Match Audited |
| **Spend by Category** | $\sum(\text{total\_amount})$ grouped by component category | `enterprise_purchase_orders` $\bowtie$ `components` (`category`) | Authoritative Aggregate |
| **Category Percentages** | $(\text{Category Spend} / \text{Total Spend}) \times 100$ | Normalized to sum to exactly 100.0% | Mathematical Normalization |
| **Network Risk Score** | $\frac{1}{N} \sum (1.0 - \text{reliability\_score}) \times 100$ | `supplier_profiles` (`reliability_score`) | Trailing Empirical SLA |
| **OTIF Delivery Rate** | $\frac{1}{N} \sum \text{otif\_rate\_percent}$ across performance records | `supplier_performance_records` (`otif_rate_percent`) | Historical Logistical Data |
| **Potential Savings** | $(\text{Baseline Price} - \text{Best Quoted Price}) \times \text{Qty}$ | `rfqs` (`target_price`) vs `quotations` (`unit_price`) | Projected Sourcing Delta |
| **Negotiated Savings** | $(\text{Quoted Price} - \text{Agreed Price}) \times \text{Qty}$ | `negotiations` (`initial_quoted_price`, `agreed_unit_price`) | Contractually Approved |
| **Realized Savings** | $\sum(\text{Catalog Price} - \text{PO Price}) \times \text{Qty}$ | `enterprise_purchase_orders` (delivered) vs `supplier_catalog_items` | Audited Realized Spend |

---

## 7. Domestic Indian Logistics & Location-Aware Sourcing

RECONCILE integrates an authoritative domestic Indian logistics engine (`IndianLogisticsService`):

### 1. Great-Circle Distance Calculation (Haversine Formula)
$$d = 2R \arcsin \left( \sqrt{\sin^2\left(\frac{\Delta \phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta \lambda}{2}\right)} \right)$$
where $R = 6,371\text{ km}$. Road routing adjusts distance with an empirical highway winding factor of 1.25.

### 2. Road Freight Tariff Structure
- **Baseline Tariff**: ₹8.50 per km per metric ton across National Highway corridors (NH-44, NH-48, Golden Quadrilateral).
- **Unit Freight Calculation**:
  $$\text{Unit Freight (₹)} = \frac{\text{Distance (km)} \times \text{Tariff Rate} \times \text{Component Weight (kg)}}{1,000}$$
- **Transit Insurance**: 0.5% of component base value covering high-value electronics in transit.

### 3. Landed Cost Formula
$$\text{Total Landed Unit Cost} = (\text{Base Price} - \text{Volume Discount}) + \text{Freight} + \text{Packaging} + \text{Insurance} + \text{GST (18\%)}$$

---

## 8. Multi-Agent Commercial Negotiation Engine

Autonomous negotiation is conducted between specialized software agents:
- **Buyer Agent**: Strives to minimize procurement expenditure while satisfying delivery lead times, dual-sourcing requirements, and supplier reliability SLAs.
- **Seller Agent (`SellerAgentPolicyEngine`)**: Protects supplier gross margins, computes concession curves based on order quantity, and rejects counteroffers breaching minimum cost floors.
- **Cryptographic Event Ledger (`negotiation_events`)**: Records every offer, counteroffer, and policy evaluation with tenant isolation and audit immutability.

---

## 9. Automated Test Suite & Verification Results

### Automated Backend Tests
All tests run against live database fixtures using Pytest:

```bash
# Run Phase 10 Authoritative ERP Dashboard test suite
/home/Sohan/PROJECTS/RECONCILE/.venv/bin/pytest backend/tests/test_phase10_erp_dashboard.py -v
```

**Results: 10/10 Passed (100%)**
- `test_01_executive_kpis_from_database_fixtures`: Verified live DB aggregation in INR.
- `test_02_reporting_period_and_category_filtering`: Verified multi-quarter and category filters.
- `test_03_commitment_vs_delivered_vs_reconciled_spend`: Verified separation of commitments vs delivered vs audited spend.
- `test_04_component_purchasing_overview_allocation`: Verified Component Purchasing Overview table data.
- `test_05_multiple_offers_and_savings_comparison`: Verified multi-supplier catalog comparison.
- `test_06_historical_po_price_preservation`: Verified historical PO prices are preserved.
- `test_07_kpi_drilldown_auditability`: Verified provenance and drill-down audit ledger.
- `test_08_spend_by_category_chart_normalization`: Verified donut chart amounts match total spend and sum to 100.0%.
- `test_09_location_aware_sourcing_layers`: Verified freight and transit recalculation across destination hubs.
- `test_10_tenant_isolation_and_authorization`: Verified seller cannot access buyer ERP records.

### Negotiation & Platform Test Suites
- `backend/tests/test_negotiation_hardening.py` + `backend/tests/test_negotiation_campaigns.py`: **17/17 Passed (100%)**
- `backend/tests/test_disruption_monitoring.py`: **8/8 Passed (100%)**
- `backend/tests/test_company_control_center.py`: **8/8 Passed (100%)**
- `backend/tests/test_component_sourcing.py`: **8/8 Passed (100%)**
- `backend/tests/test_enterprise_expansion.py`: **7/7 Passed (100%)**
- `backend/tests/test_enterprise_hardening.py`: **9/9 Passed (100%)**
- `backend/tests/test_enterprise_platform.py`: **7/7 Passed (100%)**
- `backend/tests/test_enterprise_suite.py`: **8/8 Passed (100%)**
- `backend/tests/test_india_sourcing_logistics.py`: **7/7 Passed (100%)**

### Frontend Production Build
```bash
npm --prefix frontend run build
```
- **TypeScript Typecheck**: Zero errors (`tsc` passed cleanly).
- **Vite Bundle Compilation**: 2,100 modules transformed, production assets generated in `frontend/dist`.

---

## 10. Setup & Running Locally

### Prerequisites
- Python 3.10+
- Node.js 18+ and npm
- Supabase PostgreSQL database connection configured in `.env`

### Environment Configuration (`.env`)
```env
APP_NAME=Reconcile
APP_ENV=development
API_V1_STR=/api/v1
DATABASE_URL=postgresql+asyncpg://<user>:<password>@<host>:5432/postgres
DATABASE_URL_SYNC=postgresql://<user>:<password>@<host>:5432/postgres
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_ANON_KEY=<anon-key>
SUPABASE_SERVICE_ROLE_KEY=<service-role-key>
GROQ_KEY=<groq-api-key>
```

### Starting Backend Server
```bash
PYTHONPATH=backend /home/Sohan/PROJECTS/RECONCILE/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Starting Frontend Server
```bash
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

Access the application in your browser at `http://127.0.0.1:5173`.

### Demo User Accounts
All accounts use password: `123`

| Persona | Email | Organization | Access Level |
|---|---|---|---|
| **Buyer Lead** | `buyer@gmail.com` | Apex Mobile Technologies Inc. | Full Buyer ERP, Sourcing, Negotiation & Policies |
| **Seller 1 (RAM)** | `seller1@gmail.com` | Micronix Semiconductor Ltd. | Supplier Portal, Catalog, Order Fulfillment |
| **Seller 2 (Display)** | `seller2@gmail.com` | VisionTech OLED Solutions | Supplier Portal, Active Master Supply Agreement |
| **Seller 3 (Camera)** | `seller3@gmail.com` | OptiCore Sensor Labs | Supplier Portal, Quotations & Solicitations |