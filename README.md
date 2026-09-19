# RECONCILE

> **Autonomous B2B Procurement Intelligence, Policy-Governed Decision Infrastructure, and Agent-to-Agent Commerce Platform.**

[![Architecture](https://img.shields.io/badge/Architecture-Enterprise--Grade-blue?style=flat-square)](.)
[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.10+-009688?style=flat-square&logo=fastapi)](.)
[![Frontend](https://img.shields.io/badge/Frontend-React%2019%20%7C%20TypeScript%20%7C%20Vite%208-61dafb?style=flat-square&logo=react)](.)
[![Database](https://img.shields.io/badge/Database-PostgreSQL%20%7C%20Supabase-336791?style=flat-square&logo=postgresql)](.)
[![Optimization](https://img.shields.io/badge/Optimization-Google%20OR--Tools%20%28MILP%29-F9AB00?style=flat-square)](.)
[![LLM Resilience](https://img.shields.io/badge/LLM-Groq%20Multi--Key%20Failover-orange?style=flat-square)](.)
[![Test Suite](https://img.shields.io/badge/Tests-67%2F67%20Passing-brightgreen?style=flat-square)](.)

---

## Overview

**RECONCILE** is an enterprise-grade procurement intelligence and autonomous decision infrastructure platform designed for complex supply chains and discrete manufacturing. It unifies multi-tier supplier scoring, request for quotation (RFQ) workflows, bounded agent-to-agent negotiations, multi-criteria decision analysis (MCDA), mathematical volume-allocation optimization (Google OR-Tools MILP), human-in-the-loop policy governance, immutable decision ledgers, 4-way commercial reconciliation, and multi-tier disruption blast radius modeling.

RECONCILE enforces a strict architectural boundary between probabilistic language models and deterministic operational execution:
- **Large Language Models (Groq / Llama 3.3 70B Versatile)** handle natural language processing, document extraction, contextual explanations, grounded narratives, and unstructured communication.
- **Deterministic Engines (Python, SQLAlchemy, Google OR-Tools, PostgreSQL)** handle all pricing tiers, landed-cost calculations, supplier health and scorecard metrics, multi-criteria ranking, allocation optimization, policy compliance evaluation, state machine transitions, financial reconciliations, and cryptographic audit records.

---

## Why Reconcile

Traditional Enterprise Resource Planning (ERP) systems record transactions after decisions are made, while modern AI chat interfaces hallucinate unconstrained financial figures and expose private vendor margins. 

RECONCILE bridges this gap as an **intelligent decisioning layer**:
1. **Zero Hallucinated Numbers**: Prices, lead times, capacities, discounts, taxes, and optimal supplier splits are computed deterministically.
2. **True Two-Sided Agent Architecture**: Buyer and Seller agents interact through an authorized messaging protocol with private data sandboxing. Seller margin floors and buyer budget ceilings are never shared or leaked across the agent boundary.
3. **Auditable Decision Ledger**: Every critical procurement action produces an explainable, timestamped decision record detailing candidate rankings, mathematical trade-offs, evaluated policies, and human approvers.
4. **Resilient Under LLM Outage**: Core procurement operations, optimization, and policy execution function even when LLM endpoints experience latency or rate limits.

---

## Core Capabilities

- **Component Intelligence & BOM Explorer**: Deep component bills of materials, alternate supplier mapping, target costs, and real-time inventory buffers.
- **RFQ & Quotation Matrix**: Structured RFQs, automated broadcast to qualified suppliers, quotation tier normalization, and version history.
- **Deterministic Landed Cost Engine**: Baseline unit cost, volume discount curves, logistics/freight tariffs, import duties, and insurance calculation.
- **Scorecards & Dynamic MCDA**: Weighted evaluation across cost, quality, on-time delivery (OTIF), ESG, financial stability, and lead time variance with interactive sensitivity recalculation.
- **MILP Allocation Optimizer (Google OR-Tools)**: Mixed-integer linear programming solving multi-supplier allocation under capacity constraints, minimum order quantities (MOQ), and dual-sourcing quotas.
- **Bounded Autonomous Negotiation**: Multi-round automated counter-offers governed by strict buyer price ceilings and seller margin floors.
- **Policy-as-Code Engine (v1.4)**: Centralized, versioned organizational policy rules with pre-execution simulation and threshold-based human escalation.
- **Procurement Decision Ledger**: Immutable rationale and timeline records answering *"Why did RECONCILE select this supplier over alternatives?"*
- **Multi-Tier Risk Dependency Graph**: Graph traversal mapping Supplier $\to$ Component $\to$ Purchase Order $\to$ Production Line $\to$ Customer Commitment.
- **Deterministic Digital Twin Simulator**: 3-stage impact modeling (Current State $\to$ Disruption Scenario $\to$ Optimized Response) for price shocks, supplier failures, and freight surges.
- **4-Way Financial Reconciliation**: Automated commercial match auditing across Quotation $\to$ Purchase Order $\to$ Inbound Shipment $\to$ Vendor Invoice.
- **Master Data Quality Auditor**: Continuous scanning for zero-prices, expired quotes, orphan foreign keys, impossible lead times, and unit inconsistencies.
- **Enterprise Operations & Telemetry Center**: Real measured database latency, Groq API round-trip times, ERP adapter health, and end-to-end lifecycle trace inspection (`TRACE-ID`).
- **AI Fleet Governance**: Capability boundaries, model configurations, allowed tool registries, autonomous thresholds, and real-time permission testing.

---

## Architecture Diagrams

### 1. System Architecture

```mermaid
flowchart TB
    subgraph ClientLayer["Frontend Layer (React 19 + TypeScript + Vite)"]
        UI[Enterprise Web Console]
        Palette[Global Command Palette]
        CopilotModal[Grounded AI Copilot]
    end

    subgraph APILayer["API Gateway & Controllers (FastAPI)"]
        AuthMiddleware[JWT Auth & Tenant Isolation]
        APIRoutes["REST Endpoints (/rfqs, /quotes, /decision-ledger, /risk-graph, /policies)"]
    end

    subgraph AgentLayer["Agent Execution & Sandboxing"]
        BuyerAgent["Buyer Sourcing Agent"]
        AgentBus["Secure Agent-to-Agent Communication Bus"]
        SellerFleet["Seller Agent Fleet (Micronix, Lumina, OptiCore)"]
    end

    subgraph DeterministicEngines["Deterministic Core Engines"]
        PricingEngine["Landed Cost & Volume Pricing"]
        MCDA["MCDA Scoring Engine"]
        ORTools["Google OR-Tools (MILP Allocator)"]
        PolicyEngine["Policy-as-Code Engine (v1.4)"]
        WorkflowSM["State Machine Workflow Engine"]
        RiskGraph["Risk Dependency Graph Engine"]
        ReconciliationEngine["4-Way Match Reconciliation"]
        DataQuality["Master Data Quality Engine"]
    end

    subgraph PersistenceLayer["Data Layer (PostgreSQL / Supabase)"]
        DB[(reconcile_db)]
        RLS[Row Level Security]
        AuditOutbox[(Immutable Audit & Event Outbox)]
    end

    subgraph ExternalAdapters["Enterprise Integration Adapters"]
        SAP[SAP S/4HANA Adapter]
        Oracle[Oracle ERP Adapter]
        Dynamics[MS Dynamics 365 Adapter]
        WMS[WMS / TMS Logistics]
        GroqFleet[Groq Multi-Key Key-Ring]
    end

    UI --> AuthMiddleware
    AuthMiddleware --> APIRoutes
    APIRoutes --> AgentLayer
    APIRoutes --> DeterministicEngines
    BuyerAgent --> AgentBus
    AgentBus --> SellerFleet
    SellerFleet -.->|Private Data Access Only| DB
    BuyerAgent -.->|Buyer Scope Access Only| DB
    DeterministicEngines --> DB
    DeterministicEngines --> AuditOutbox
    APIRoutes --> ExternalAdapters
    BuyerAgent --> GroqFleet
```

---

### 2. Buyer/Seller Agent Architecture

```mermaid
sequenceDiagram
    autonumber
    participant B_User as Buyer Procurement Manager
    participant B_Agent as Buyer Sourcing Agent
    participant Bus as Agent Communication Bus
    participant S_Agent as Seller Autonomous Agent
    participant S_DB as Seller Private Data Store
    participant Opt as Deterministic Optimizer

    B_User->>B_Agent: Issue RFQ for 40,000 RAM Modules (Ceiling: ₹850/unit)
    B_Agent->>Bus: Dispatch RFQ-2026-00491
    Bus->>S_Agent: Deliver RFQ Specification
    Note over S_Agent,S_DB: Seller Agent executes in secure sandbox
    S_Agent->>S_DB: Query Available Inventory & Capacity
    S_Agent->>S_DB: Read Private Cost & Margin Floor (e.g. ₹780)
    Note over S_Agent: Computes quote deterministically (Margin floor NEVER leaked)
    S_Agent->>Bus: Return Signed Quotation (Base: ₹840, Lead Time: 12 days)
    Bus->>B_Agent: Deliver Normalized Quotation
    B_Agent->>Opt: Ingest into Landed Cost & MCDA
    Opt-->>B_Agent: Rank & Identify Optimal Negotiation Target (₹815)
    B_Agent->>Bus: Send Counter-Offer ₹810
    S_Agent->>S_Agent: Check Seller Boundary (₹810 >= ₹780: ACCEPTABLE)
    S_Agent->>Bus: Counter at ₹815 with Volume Lock
    Bus->>B_Agent: Offer Accepted within Bounds
    B_Agent->>B_User: Present Final Award Recommendation for Approval
```

---

### 3. Procurement Workflow State Machine

```mermaid
stateDiagram-v2
    [*] --> DRAFT: Create RFQ
    DRAFT --> SENT: Broadcast to Suppliers
    SENT --> RESPONSES_RECEIVED: Inbound Quotations
    RESPONSES_RECEIVED --> COMPARISON: Landed Cost & MCDA
    COMPARISON --> NEGOTIATION: Bounded Counter-Offers
    NEGOTIATION --> AWARDED: Policy & Human Approval
    AWARDED --> CLOSED: Purchase Order Executed
    CLOSED --> [*]

    state QuotationLifecycle {
        [*] --> Q_DRAFT
        Q_DRAFT --> SUBMITTED
        SUBMITTED --> UNDER_REVIEW
        UNDER_REVIEW --> Q_NEGOTIATION
        Q_NEGOTIATION --> ACCEPTED
        Q_NEGOTIATION --> REJECTED
        SUBMITTED --> EXPIRED
    }

    state PurchaseOrderLifecycle {
        [*] --> PENDING_APPROVAL
        PENDING_APPROVAL --> APPROVED: Policy Threshold Cleared
        APPROVED --> PO_SENT
        PO_SENT --> ACKNOWLEDGED
        ACKNOWLEDGED --> IN_TRANSIT
        IN_TRANSIT --> PARTIALLY_DELIVERED
        PARTIALLY_DELIVERED --> DELIVERED
        DELIVERED --> PO_CLOSED
    }
```

---

### 4. Decision Flow & Explainability

```mermaid
flowchart LR
    Trigger[Procurement Trigger\nRFQ / Price Shock] --> DataSnapshot[Data Provenance Snapshot\nTimestamp & Freshness]
    DataSnapshot --> Sieve[Eligibility Filtering\nCapacity & Geography]
    Sieve --> Scoring[Dynamic MCDA Engine\nCost, Quality, Lead Time, ESG]
    Scoring --> Solver[Google OR-Tools MILP\nCost Minimization with MOQs]
    Solver --> PolicyCheck[Policy-as-Code Engine v1.4\nAuthority Limits & Concentration]
    PolicyCheck --> DecisionRecord[Decision Ledger Entry\nExplainability Timeline]
    DecisionRecord --> UIExplain[UI: 'Why did Reconcile choose this?']
```

---

### 5. Multi-Tier Risk Dependency Graph

```mermaid
flowchart TD
    subgraph Tier1["Tier-1 Suppliers"]
        S1["Micronix Semiconductor Ltd."]
        S2["Lumina Optronics Co."]
    end

    subgraph Components["Critical BOM Components"]
        C1["LPDDR5 16GB RAM Module"]
        C2["OLED Display Panel 6.7''"]
    end

    subgraph Orders["Active Purchase Orders"]
        PO1["PO-2026-0881 (₹33,600,000)"]
        PO2["PO-2026-0882 (₹14,000,000)"]
    end

    subgraph Lines["Production Facilities"]
        L1["Factory Line Alpha - Flagship Assembly"]
        L2["Factory Line Beta - Sub-Assembly"]
    end

    subgraph Deliveries["Customer Commitments"]
        CO1["Customer Order C-901 (Reliance Retail)"]
        CO2["Customer Order C-902 (Global Direct)"]
    end

    S1 -->|Supplies| C1
    S2 -->|Supplies| C2
    C1 -->|Allocated to| PO1
    C2 -->|Allocated to| PO2
    PO1 -->|Feeds| L1
    PO2 -->|Feeds| L1
    PO1 -->|Feeds| L2
    L1 -->|Fulfills| CO1
    L2 -->|Fulfills| CO2

    classDef atRisk fill:#4c0519,stroke:#e11d48,stroke-width:2px;
    classDef healthy fill:#022c22,stroke:#059669,stroke-width:2px;
    class S1,C1,PO1,L1,CO1 atRisk;
    class S2,C2,PO2,L2,CO2 healthy;
```

---

## Technology Stack

| Layer | Technology | Rationale & Responsibility |
|---|---|---|
| **Frontend Framework** | React 19 + TypeScript + Vite 8 | High-density enterprise dashboard, zero runtime type errors, fast HMR |
| **Styling & Icons** | Tailwind CSS + Lucide React | Clean, restrained dark-mode enterprise styling with subtle micro-animations |
| **API Server** | FastAPI (Python 3.10+) | High-throughput async REST endpoints with Pydantic v2 data validation |
| **Database** | PostgreSQL 16+ / Supabase | Relational integrity, foreign keys, and Row Level Security (RLS) |
| **Optimization Solver** | Google OR-Tools (CBC/SCIP MILP) | Deterministic multi-objective allocation subject to capacity and MOQ constraints |
| **LLM Provider** | Groq (`llama-3.3-70b-versatile`) | Fast natural language extraction, structured drafting, and grounded reasoning |
| **LLM Resilience** | Multi-Key Keyring + Exponential Backoff | Seamless fallback across multiple API keys with rate-limit cooldown handling |
| **Testing Suite** | Pytest + pytest-asyncio | 67 automated unit, integration, and security tests covering all platform engines |

---

## Database Architecture

The PostgreSQL schema enforces strict relational integrity, organization scoping (`organization_id`), and immutable audit logging across the following primary tables:

1. **`organizations`**: Buyer and seller tenant identities (`BUYER`, `SELLER`).
2. **`components`**: Master catalog of bill of materials, SKUs, baseline costs, and safety stocks.
3. **`suppliers`**: Supplier profiles, operational capabilities, health scores, and risk indicators.
4. **`rfqs` & `rfq_items`**: Buyer tender requests with target quantities and deadline dates.
5. **`quotations` & `quotation_items`**: Vendor bids with volume price tiers, lead times, and validity dates.
6. **`quotation_versions`**: Immutable historical versions of bids during multi-round negotiations.
7. **`purchase_orders` & `po_items`**: Legally binding commercial commitments with approval statuses.
8. **`shipments` & `shipment_milestones`**: Real-time logistics, tracking numbers, and carriers.
9. **`contracts`**: Master service agreements, annual spending caps, and agreed discounts.
10. **`decision_ledger`**: Complete historical audit trail of mathematical optimization and sourcing decisions.
11. **`workflow_transition_history`**: State machine validation transitions recording actor, timestamp, and reason.
12. **`policy_definitions`**: Policy-as-code configuration rules with evaluation conditions and severities.
13. **`domain_events`**: Append-only transactional event outbox for reactive system updates.
14. **`financial_reconciliation_records`**: 4-way match audit records tracking unit price, freight, and tax variances.
15. **`data_quality_issues`**: Audit log of detected master data defects and suggested remediation actions.
16. **`production_lines` & `customer_orders`**: Operational nodes for the multi-tier risk dependency graph.
17. **`audit_logs`**: Append-only platform audit entries with actor, action, before/after states, and trace IDs.

---

## Repository Structure

```
RECONCILE/
├── backend/
│   ├── app/
│   │   ├── agents/                   # Multi-agent fleet (Supervisor, Sourcing, Reasoning, Seller)
│   │   │   ├── agent_tools.py        # RBAC-sandboxed agent tool registry
│   │   │   ├── reasoning_agent.py    # Grounded narrative and justification generator
│   │   │   ├── seller_agent.py       # Sandboxed seller agent with private data insulation
│   │   │   ├── sourcing_agent.py     # Sourcing coordinator
│   │   │   └── supervisor_agent.py   # Pipeline state machine coordinator
│   │   ├── api/                      # Enterprise REST API route controllers
│   │   │   ├── routes_auth.py        # JWT authentication and demo login
│   │   │   ├── routes_components.py  # BOM and component intelligence
│   │   │   ├── routes_contracts.py   # Contracts, POs, and shipment logistics
│   │   │   ├── routes_data_quality.py # Master data quality auditor
│   │   │   ├── routes_decision_ledger.py # Decision ledger and explainability timeline
│   │   │   ├── routes_governance.py  # AI governance fleet and tool authorization
│   │   │   ├── routes_negotiation.py # Multi-round commercial negotiations
│   │   │   ├── routes_observability.py # System telemetry and lifecycle trace explorer
│   │   │   ├── routes_policy_engine.py # Policy-as-code and pre-execution simulation
│   │   │   ├── routes_reconciliation.py # 4-way financial commercial reconciliation
│   │   │   ├── routes_rfqs.py        # RFQ broadcast and quote ingestion
│   │   │   ├── routes_risk_graph.py  # 5-tier risk dependency graph
│   │   │   ├── routes_scorecards.py  # Scorecards and interactive MCDA recalculation
│   │   │   ├── routes_whatif.py      # Digital twin multi-scenario simulation
│   │   │   └── ...
│   │   ├── db/                       # SQLAlchemy database session and models
│   │   ├── integration/              # ERP adapters (SAP, Oracle, Dynamics, WMS, TMS)
│   │   ├── models/                   # Database ORM models (enterprise, supplier, rfq, etc.)
│   │   ├── optimization/             # Google OR-Tools MILP solver and MCDA formulas
│   │   ├── services/                 # Business logic and domain services
│   │   │   ├── data_quality_engine.py
│   │   │   ├── decision_ledger_service.py
│   │   │   ├── digital_twin_simulator.py
│   │   │   ├── financial_reconciliation_service.py
│   │   │   ├── groq_provider.py      # Multi-key Groq keyring with failover
│   │   │   ├── policy_as_code_engine.py
│   │   │   ├── risk_graph_engine.py
│   │   │   └── workflow_engine.py    # State-machine transition engine
│   │   └── main.py                   # FastAPI application initialization & mounting
│   ├── seed/                         # Deterministic enterprise demo seed scripts
│   ├── tests/                        # 67 comprehensive unit, integration, and security tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.ts             # Typed REST API client for all endpoints
│   │   ├── components/               # Header, Sidebar, CommandPalette, CopilotModal, etc.
│   │   ├── context/                  # AuthContext, ThemeContext
│   │   ├── types/                    # TypeScript interfaces for domain entities
│   │   └── views/                    # Enterprise views (DecisionLedger, RiskGraph, Operations, etc.)
│   ├── package.json
│   └── vite.config.ts
├── supabase/migrations/              # SQL migrations for database schema and RLS
└── README.md
```

---

## Local Development

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** & `npm`
- **PostgreSQL 14+** (running locally or via Supabase)

### 1. Environment Configuration

Copy `.env.example` to `.env` in the root directory:

```bash
cp .env.example .env
```

Ensure the following variables are configured:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/reconcile_db
SECRET_KEY=reconcile_super_secure_jwt_secret_key_prod_2026_enterprise
GROQ_API_KEY=gsk_your_primary_groq_key
GROQ_KEY2=gsk_your_secondary_groq_key
GROQ_KEY3=gsk_your_tertiary_groq_key
GROQ_MODEL=llama-3.3-70b-versatile
```

### 2. Database Migration & Seeding

Apply migrations and populate the deterministic enterprise demonstration dataset:

```bash
# Run PostgreSQL migrations
psql -U postgres -d reconcile_db -f supabase/migrations/20260919000003_enterprise_transformation_suite.sql

# Seed deterministic enterprise dataset
cd backend
source reco/bin/activate
python seed/seed_enterprise_demo.py
```

### 3. Running the Application

**Start the Backend:**
```bash
cd backend
source reco/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Start the Frontend:**
```bash
cd frontend
npm install
npm run dev
```

The application will be accessible at `http://localhost:5173`.

---

## Running Tests

Execute the complete backend test suite:

```bash
cd backend
source reco/bin/activate
PYTHONPATH=. pytest tests/ -v
```

**Verified Test Result:**
```
============================= 67 passed in 13.80s ==============================
```

To run the frontend production build and type check:

```bash
cd frontend
npm run build
```

**Verified Build Result:**
```
✓ 2099 modules transformed.
dist/index.html                   1.11 kB │ gzip:   0.64 kB
dist/assets/index-BRoZBJhs.css   58.44 kB │ gzip:   9.86 kB
dist/assets/index-cqq1_eCe.js   902.96 kB │ gzip: 216.85 kB
✓ built in 1.19s
```

---

## Demo Accounts

The following deterministic pre-seeded demo accounts are available for testing role-based tenant isolation:

| Role | Email | Password | Organization Name | Permitted Scope |
|---|---|---|---|---|
| **Buyer** | `buyer@gmail.com` | `123` | Apex Mobile Technologies Inc. | Full Procurement Workspace, RFQs, Optimization, Decision Ledger |
| **Seller 1** | `seller1@gmail.com` | `123` | Micronix Semiconductor Ltd. | Private RAM Catalog, Capacity, Consignments, Quote Generation |
| **Seller 2** | `seller2@gmail.com` | `123` | Lumina Optronics Co. | Private Display Catalog, Inventory, Counter-offers |
| **Seller 3** | `seller3@gmail.com` | `123` | OptiCore Sensor Labs | Private Sensor Catalog, Production Scheduling |

*Note: These accounts are strictly for local demonstration and evaluation.*

---

## Flagship End-to-End Demo Flow

Follow this end-to-end flow to experience the full platform capabilities:

1. **Login as Buyer**: Sign in using `buyer@gmail.com` / `123`.
2. **Explore BOM Intelligence**: Open **Component Intelligence** to inspect `COMP-RAM-001` (LPDDR5 16GB RAM) and compare existing qualified suppliers.
3. **Inspect Supplier 360°**: Navigate to **Scorecards & MCDA** and adjust criteria weights (Cost vs OTIF vs Quality); observe real-time deterministic score updates.
4. **Issue RFQ**: Navigate to **RFQ & Quote Matrix** and broadcast a request for quotation to candidate vendors.
5. **Ingest Seller Quotes**: Seller agents evaluate catalog parameters in their isolated sandboxes and respond with structured, normalized price tiers.
6. **Execute Bounded Negotiation**: Open **Negotiation Center**, select a quote, and trigger automated counter-offers. Verify that offers stay strictly within buyer and seller policy boundaries.
7. **Evaluate Policy Compliance**: Navigate to **Policy & Approvals** to simulate Policy v1.4 evaluation. High-value transactions trigger human approval workflows.
8. **Inspect Decision Ledger**: Open **Decision Ledger** and select `DEC-2026-0881` to view the explainability timeline and candidate trade-off matrix.
9. **Trace Multi-Tier Risk**: Open **Risk Dependency Graph**, select *Micronix Semiconductor Ltd.*, and simulate a disruption. Observe the deterministic blast radius propagating to components, active POs, factory lines, and customer commitments.
10. **Simulate Digital Twin Scenarios**: Open **Scenario Simulator** and apply a `+15% Price Shock` or `Supplier Failure` to view the 3-stage impact comparison (Current $\to$ Disrupted $\to$ Optimized).
11. **Conduct 4-Way Reconciliation**: Open **4-Way Reconciliation** to view commercial match auditing across Quotation $\to$ PO $\to$ Shipment $\to$ Invoice.
12. **Audit Master Data**: Open **Master Data Quality** and run an audit to inspect real-time integrity scores and actionable remediation items.
13. **Inspect Operations & Traces**: Open **Operations & Traces** to view measured API and database latencies, Groq keyring health, and complete lifecycle traces (`RFQ-2026-00491`).
14. **Verify Tenant Isolation**: Log out and sign in as `seller1@gmail.com`. Confirm that Micronix has access only to its own catalog and quotes, with zero visibility into competitor pricing or buyer private budgets.

---

## AI Safety & Sandboxing

RECONCILE implements rigorous defense-in-depth safeguards against AI failure modes:

- **Untrusted Input Sanitation**: Supplier emails, quotation PDFs, and external webhooks are treated as untrusted user input and never passed directly into execution environments.
- **Prompt Injection Immunity**: LLM outputs are strictly constrained to JSON schemas and cannot invoke database mutations, grant approvals, or alter policies.
- **Strict Role-Based Agent Boundaries**:
  - The **Buyer Agent** cannot view seller private costs, margin floors, or competitor bids.
  - The **Seller Agent** cannot view buyer private reservation prices, budgets, or competing quotes.
- **Deterministic Circuit Breaker**: If Groq API experiences outages or returns malformed structured responses, the system automatically falls back to deterministic rule-based algorithms.

---

## Data & Simulation Disclaimer

All supplier names, part numbers, pricing figures, disruption scenarios, and transactional histories included in the default demonstration environment are **SYNTHETIC / SIMULATION DATA** generated for benchmarking and architectural validation.

---

## Roadmap

- [x] State-machine workflow engine with immutable transition logging
- [x] First-class explainable Decision Ledger with trade-off matrices
- [x] Centralized Policy-as-Code engine (v1.4) with pre-execution simulation
- [x] Two-sided agent sandbox with private data insulation
- [x] Multi-tier risk dependency graph traversal
- [x] 3-phase Digital Twin scenario engine
- [x] 4-way commercial financial reconciliation
- [x] Master data quality auditing engine
- [x] Enterprise Operations Center with distributed lifecycle tracing
- [x] AI Governance Fleet manager
- [ ] Enterprise Single Sign-On (SSO) via SAML 2.0 / OIDC
- [ ] Direct EDI (ANSI X12 / EDIFACT) bidirection translation gateway
- [ ] Real-time satellite logistics and AIS vessel tracking ingestion

---

## License

This project is licensed under the Apache 2.0 License. See the `LICENSE` file for details.
