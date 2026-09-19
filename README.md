# RECONCILE

> **Autonomous B2B Procurement Intelligence, Policy-Governed Decision Infrastructure, and Agent-to-Agent Commerce Platform.**

[![Architecture](https://img.shields.io/badge/Architecture-Enterprise--Grade-blue?style=flat-square)](.)
[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.10+-009688?style=flat-square&logo=fastapi)](.)
[![Frontend](https://img.shields.io/badge/Frontend-React%2019%20%7C%20TypeScript%20%7C%20Vite%208-61dafb?style=flat-square&logo=react)](.)
[![Database](https://img.shields.io/badge/Database-PostgreSQL%20%7C%20Supabase-336791?style=flat-square&logo=postgresql)](.)
[![Optimization](https://img.shields.io/badge/Optimization-Google%20OR--Tools%20%28MILP%29-F9AB00?style=flat-square)](.)
[![LLM Resilience](https://img.shields.io/badge/LLM-Groq%20Multi--Key%20Failover-orange?style=flat-square)](.)
[![Test Suite](https://img.shields.io/badge/Tests-76%2F76%20Passing-brightgreen?style=flat-square)](.)

---

## Overview

**RECONCILE** is an enterprise procurement intelligence and autonomous decision infrastructure platform engineered for discrete manufacturing, electronics, and multi-tier supply chains. It bridges the gap between probabilistic reasoning models and mission-critical deterministic financial and operational execution.

The platform provides an end-to-end procurement lifecycle engine: from bill-of-materials component intelligence and automated RFQ generation to bounded multi-agent negotiation, Google OR-Tools mathematical allocation, policy-as-code enforcement, immutable decision ledgers, multi-tier risk dependency blast-radius analysis, and 4-way commercial financial reconciliation.

---

## Problem

Modern global supply chains and procurement organizations face three structural vulnerabilities:

1. **ERP Systems Are Purely Post-Facto**: Legacy ERP suites (SAP, Oracle) record transactions after purchasing decisions are already made. They provide minimal real-time intelligence for complex supplier trade-offs, allocation optimization, or disruption response.
2. **Generative AI Risk in Financial Operations**: Generic LLM assistants hallucinate numbers, miscalculate tiered volume pricing, drift on tax/freight boundaries, and accidentally leak confidential vendor margin floors or buyer reservation ceilings.
3. **Data Silos & Lack of Decision Provenance**: Procurement teams cannot explain *why* an algorithm awarded an order to Supplier A over Supplier B when challenged by audit, compliance, or finance committees.

---

## Solution

RECONCILE solves these challenges through a dual-engine architecture:

- **Probabilistic Layer (Groq / Llama 3.3 70B Versatile)**: Confined strictly to natural language processing, vendor reply extraction, grounded contextual narratives, and human-facing summaries. LLMs are never permitted to execute code, mutate status fields, or calculate final monetary amounts.
- **Deterministic Layer (Python, SQLAlchemy, Google OR-Tools, PostgreSQL)**: Executes all pricing math, landed-cost evaluations, multi-criteria scoring (MCDA), capacity allocation optimization, state-machine transitions, policy validation, and audit recording.

---

## Core Capabilities

1. **Component Intelligence**: Bill of materials explorer, alternate vendor mapping, safety stock monitoring, and live inventory buffers.
2. **RFQ & Quotation Center**: Structured RFQ broadcasts, quotation tier normalization, and revision versioning.
3. **Deterministic Pricing Engine**: Base pricing, volume discount step-curves, logistics tariffs, import duties, and landed-cost calculations.
4. **Dynamic MCDA Engine**: Sensitivity-adjustable multi-criteria decision scoring across cost, reliability, quality, lead time, and ESG.
5. **Google OR-Tools MILP Allocator**: Mixed-Integer Linear Programming determining optimal order allocations under capacity and dual-sourcing constraints.
6. **Bounded Agent-to-Agent Negotiation**: Multi-round automated counteroffer protocol with strict margin floors and reservation price ceilings.
7. **Policy-as-Code Engine (v1.4)**: Organization-scoped rule validation with pre-execution simulation and human approval gating.
8. **Procurement Decision Ledger**: Immutable, timestamped decision records detailing candidate rankings, rejected alternatives, and evaluated constraints.
9. **5-Tier Risk Dependency Graph**: Graph traversal mapping Supplier $\to$ Component $\to$ Purchase Order $\to$ Production Line $\to$ Customer Order.
10. **Digital Twin Scenario Simulator**: 3-stage deterministic simulation (`Current` $\to$ `Scenario Shock` $\to$ `Optimized Allocation`) for price shocks, supplier failures, and freight hikes.
11. **4-Way Financial Reconciliation**: Automated match auditing across Quotation $\to$ Purchase Order $\to$ Inbound Shipment $\to$ Vendor Invoice.
12. **Master Data Quality Engine**: Continuous anomaly detection for zero-prices, expired quotes, orphan records, and lead-time outliers.
13. **Enterprise Operations & Telemetry Center**: Measured database latencies, Groq round-trip times, ERP adapter health, and unified `TRACE-ID` tracking.
14. **AI Fleet Governance**: Explicit capability boundaries, permitted tool registries, autonomous action thresholds, and sandbox verification.

---

## Architecture

```mermaid
flowchart TB
    subgraph ClientLayer["Frontend Layer (React 19 + TypeScript + Vite 8)"]
        UI[Enterprise Web Console]
        Palette[Global Command Palette]
        CopilotModal[Grounded AI Copilot]
    end

    subgraph APILayer["API Gateway & Controllers (FastAPI)"]
        AuthMiddleware[JWT Auth & Multi-Tenant Scoping]
        APIRoutes["REST Endpoints (/rfqs, /quotes, /decision-ledger, /risk-graph, /policies, /seller)"]
    end

    subgraph AgentLayer["Agent Execution & Sandboxing"]
        BuyerAgent["Buyer Procurement Agent"]
        AgentBus["Secure Agent-to-Agent Communication Protocol"]
        SellerFleet["Seller Agents (Semicon Precision, OptoDisplay, SensorFab)"]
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
    end

    ClientLayer --> APILayer
    APILayer --> AgentLayer
    APILayer --> DeterministicEngines
    AgentLayer --> APILayer
    DeterministicEngines --> PersistenceLayer
    APILayer --> ExternalAdapters
```

---

## Buyer/Seller Agent Architecture

```mermaid
sequenceDiagram
    autonumber
    actor BuyerUser as Buyer Procurement Manager
    participant BuyerAgent as Buyer Procurement Agent
    participant Bus as Agent Communication Bus
    participant SellerAgent as Seller Sales Agent
    participant PrivDB as Seller Private Catalog (Sandboxed)
    participant CoreEngine as Deterministic Engine / Policy

    BuyerUser->>BuyerAgent: Broadcast RFQ (Component, Target Qty, Delivery Days)
    BuyerAgent->>Bus: Dispatch Structured RFQ Payload
    Bus->>SellerAgent: Ingest RFQ
    SellerAgent->>PrivDB: Lookup Internal Cost, Capacity & Floor Margin
    Note over SellerAgent,PrivDB: Sandboxed: Floor Margin and Internal Cost never leave Seller space
    SellerAgent->>SellerAgent: Compute Bounded Commercial Offer (Price >= Floor)
    SellerAgent->>Bus: Return Normalized Quotation Payload
    Bus->>BuyerAgent: Ingest Candidate Quotations
    BuyerAgent->>CoreEngine: Execute MCDA Scoring & OR-Tools Allocation
    CoreEngine-->>BuyerAgent: Optimal Allocation & Trade-Offs
    BuyerAgent->>BuyerUser: Present Normalized Matrix & Recommendations
```

---

## Procurement Workflow

Every procurement entity in RECONCILE progresses strictly through the `WorkflowEngine` finite state machine. Status fields cannot be mutated arbitrarily via raw API requests or frontend code.

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Sent: Broadcast RFQ
    Sent --> ResponsesReceived: Seller Quotes Ingested
    ResponsesReceived --> Negotiating: Counteroffer Round
    Negotiating --> ResponsesReceived: Terms Updated
    ResponsesReceived --> Awarded: Award Selected Quote

    state "Purchase Order Flow" as POFlow {
        PendingApproval --> Approved: Human Approval / Policy Pass
        PendingApproval --> Rejected: Policy Violation
        Approved --> Sent: Transmit to Supplier
        Sent --> Acknowledged: Supplier Confirmation
        Acknowledged --> InTransit: Carrier Dispatch
        InTransit --> Delivered: Receiving Dock Verification
        Delivered --> Closed: 4-Way Match Complete
    }

    Awarded --> PendingApproval: Auto-Generate PO Draft
    Closed --> [*]
```

Invalid state jumps (e.g. attempting to jump from `draft` directly to `delivered`) are rejected with `InvalidWorkflowTransitionError` (HTTP 400), accompanied by transactional domain events and audit logs.

---

## Decision Engine

The Decision Engine combines multi-criteria decision analysis (MCDA) and mathematical programming:

1. **MCDA Scoring**: Normalizes supplier criteria using linear min-max transformations:
   $$\text{Score}_i = \sum_{k} w_k \cdot f_k(x_{ik})$$
   where criteria weights ($w_k$) cover unit price, historical reliability, lead time, ESG compliance, and financial stability.
2. **Google OR-Tools Mixed-Integer Linear Programming (MILP)**:
   $$\min \sum_{j} c_j \cdot x_j + \sum_{j} s_j \cdot y_j$$
   $$\text{s.t.} \quad \sum_{j} x_j = D, \quad x_j \le \text{Cap}_j \cdot y_j, \quad x_j \ge \text{MOQ}_j \cdot y_j$$
   Guarantees mathematically optimal order allocation subject to supplier capacity constraints, minimum order quantities, and dual-sourcing policies.

---

## Policy Engine

RECONCILE features a deterministic **Policy-as-Code Engine (v1.4)**:

- **Versioned Rules**: Policies are stored in `policy_definitions` with effective dates and change reasons.
- **Organization-Scoped**: Rules evaluate strictly within tenant boundaries.
- **Pre-Execution Simulation**: Sourcing teams can test proposed orders against rules before issuing commitments.
- **Enforcement Levels**:
  - `AUTO_APPROVE`: Low-risk orders matching contract terms.
  - `FLAG_FOR_REVIEW`: Orders exceeding monetary thresholds (e.g., > ₹1,00,000) or concentration limits.
  - `BLOCK`: Prohibited transactions (e.g., unvetted suppliers, expired contracts).

---

## Supplier Intelligence

The Supplier 360 intelligence layer continuously monitors:

- **Performance Scorecards**: Aggregated quality scores, OTIF percentages, lead-time variance, and risk factors.
- **Concentration Risk**: Alerts when spend with a single supplier exceeds organizational policy limits (e.g., > 40%).
- **Onboarding Workflow**: Stage-gated vendor qualification, compliance certification verification, and initial capacity audits.

---

## Risk Graph

A 5-tier dependency graph engine traversing:

$$\text{Supplier} \longrightarrow \text{Component} \longrightarrow \text{Purchase Order} \longrightarrow \text{Production Line} \longrightarrow \text{Customer Order}$$

```mermaid
graph LR
    S[Supplier: Semicon Precision] --> C1[Component: 16GB LPDDR5 RAM]
    C1 --> PO1[PO-RAM-00124]
    PO1 --> PL1[Production Line: Alpha Assembly - Pune]
    PL1 --> CO1[Customer Order: 50,000 Apex Flagship Phones]
    
    style S fill:#f97316,stroke:#ea580c,color:#fff
    style C1 fill:#3b82f6,stroke:#2563eb,color:#fff
    style PO1 fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style PL1 fill:#06b6d4,stroke:#0891b2,color:#fff
    style CO1 fill:#10b981,stroke:#059669,color:#fff
```

When a supplier disruption occurs, the engine calculates the exact **Blast Radius**: affected purchase orders, delayed production lines, at-risk revenue, and recommended alternate suppliers.

---

## Digital Twin

The Digital Twin provides deterministic multi-scenario simulation without mutating live production data:

1. **Current Baseline**: Active production allocations and contracted spend.
2. **Scenario Shock**: Injects deterministic market shocks (e.g., +15% price surge, supplier facility shutdown, freight tariff increases).
3. **Optimized Reallocation**: Re-runs the MILP solver to compute a mitigation plan with switching costs, revised landed costs, and capacity rebalancing.

---

## Decision Ledger

Every major procurement decision records a first-class entry in the **Procurement Decision Ledger**:

- **Trigger**: The operational event initiating the decision (e.g., RFQ award, disruption re-route).
- **Candidates Evaluated**: All received supplier quotations and normalized terms.
- **Rejected Candidates**: Explicit mathematical and policy rationale for unselected options.
- **Constraints & Policies**: Target delivery date, required volume, and active policy version.
- **Optimization Parameters**: Solver formulation and weights utilized.
- **Human Approver**: Authenticated user authorizing the transaction.

---

## Data Provenance

All critical business parameters maintain strict audit provenance:

- **SOURCE**: Identifies data origin (e.g., `contract_v2`, `carrier_telemetry`, `vendor_api`, `seeded_demo`).
- **UPDATED**: UTC timestamp of last verified modification.
- **FRESHNESS**: Real-time status (`VALID`, `STALE`, `EXPIRED`).
- **VERSION**: Incremental revision tracking on quotations, contracts, and policies.

---

## AI Governance

The AI Governance Center enforces strict oversight across all registered autonomous agents:

- **Model Configuration**: Model identity (e.g., `llama-3.3-70b-versatile`), temperature (0.1 for high precision), and timeout bounds.
- **Allowed Tools**: Explicit whitelist of accessible tools per agent (e.g., Buyer Agent cannot call `update_supplier_catalog_item`).
- **Action Classes**:
  - `AUTONOMOUS`: Read-only queries, RFQ drafting, quotation normalization.
  - `REQUIRES_APPROVAL`: Submitting counteroffers, issuing purchase orders.
  - `BLOCKED`: Direct database mutations, raw SQL execution, tenant boundary crossing.

---

## Security

- **Authentication**: JWT access tokens signed with HMAC-SHA256, verifying user identity, organization context, and role.
- **Prompt Injection Defense**: Vendor messages, RFQ notes, and unstructured emails are treated as untrusted strings. Commercial values are extracted using strict deterministic parsers; injection payloads attempting to authorize tools or alter policies are completely neutralized.
- **LLM Outage Resilience**: Automated Groq multi-key rotation with exponential backoff. If all LLM endpoints fail, core procurement calculations, optimization, and policy execution continue without disruption.

---

## Multi-Tenancy

Strict tenant isolation is enforced at the database and API controller layers:

- **Buyer Isolation**: Buyer A cannot query Buyer B's RFQs, purchase orders, or contracts.
- **Seller Isolation**: Seller A cannot view Seller B's catalog, costs, margins, or orders.
- **Bid Secrecy**: When a seller queries quotes on an RFQ, the API returns *only* their own quotation; competitor bids are completely masked.
- **Confidential Cost Shield**: Seller margin floors and internal unit costs are never exposed in buyer quotation payloads or API responses.

---

## Financial Reconciliation

The 4-Way Match engine verifies commercial consistency across the procurement lifecycle:

$$\text{Quotation} \longleftrightarrow \text{Purchase Order} \longleftrightarrow \text{Inbound Shipment} \longleftrightarrow \text{Vendor Invoice}$$

- Automatically identifies variances:
  - Unit Price Variance
  - Quantity Discrepancy
  - Freight & Packaging Charges
  - Tax Rate Discrepancies
- Invoices within tolerance thresholds are auto-approved; discrepancies trigger human review with exact variance breakdown.

---

## Integration Architecture

RECONCILE provides standard enterprise integration contracts:

- **SAP S/4HANA**: Syncs PO receipts, vendor masters, and material availability via RFC/OData stubs.
- **Oracle ERP Cloud**: Integrates general ledger accounts and invoice matching.
- **Microsoft Dynamics 365**: Syncs procurement requisitions and inventory status.
- **Logistics & TMS**: Ingests real-time shipment milestones, carrier tracking events, and delivery confirmations.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, TypeScript 5.5, Vite 8, Tailwind CSS, Lucide Icons, Canvas Confetti |
| **Backend** | Python 3.10+, FastAPI, SQLAlchemy 2.0 (Async + Sync), Pydantic v2 |
| **Optimization** | Google OR-Tools (Mixed-Integer Linear Programming / MILP) |
| **Database** | PostgreSQL 16 (via Supabase or local instance), Row Level Security (RLS) |
| **AI / LLM** | Groq API (`llama-3.3-70b-versatile`), Multi-Key Failover Engine |
| **Testing** | Pytest, Pytest-Asyncio, HTTPX ASGI Transport |

---

## Database

The database schema spans 34 tables organized into five modules:

1. **Core Multi-Tenancy**: `organizations`, `users`, `components`, `supplier_profiles`, `supplier_catalog`.
2. **Sourcing & RFQ**: `rfqs`, `rfq_recipients`, `quotations`, `quotation_versions`, `negotiations`, `negotiation_messages`.
3. **Orders & Logistics**: `enterprise_purchase_orders`, `shipments`, `enterprise_contracts`, `enterprise_documents`.
4. **Governance & Audit**: `approval_policies`, `approval_requests`, `audit_events`, `decision_ledger`, `policy_definitions`, `workflow_transition_history`, `domain_events`.
5. **Intelligence & Quality**: `disruption_events`, `financial_reconciliation_records`, `data_quality_issues`, `production_lines`, `customer_orders`.

---

## Repository Structure

```
RECONCILE/
├── backend/
│   ├── app/
│   │   ├── agents/            # Specialized agents (Buyer, Seller, Reasoning, Messaging)
│   │   ├── api/               # FastAPI REST route controllers
│   │   ├── core/              # Auth, security, Groq key rotation engine
│   │   ├── db/                # SQLAlchemy session, engine, and base mixins
│   │   ├── models/            # Enterprise database models
│   │   ├── schemas/           # Pydantic validation schemas
│   │   └── services/          # Core deterministic business engines
│   │       ├── decision_ledger_service.py
│   │       ├── digital_twin_simulator.py
│   │       ├── financial_reconciliation_service.py
│   │       ├── master_data_quality_engine.py
│   │       ├── policy_as_code_engine.py
│   │       ├── procurement_risk_graph.py
│   │       └── workflow_engine.py
│   ├── tests/                 # 76-test enterprise suite
│   │   ├── test_enterprise_expansion.py
│   │   ├── test_enterprise_hardening.py
│   │   ├── test_enterprise_platform.py
│   │   ├── test_enterprise_suite.py
│   │   └── test_phase1_to_phase8.py
│   ├── requirements.txt
│   └── seed_enterprise.py     # Deterministic demo data generator
├── frontend/
│   ├── src/
│   │   ├── api/               # Typed API client
│   │   ├── components/        # UI components (Header, Sidebar, Modals)
│   │   ├── context/           # Auth and theme state
│   │   └── views/             # Enterprise operational consoles
│   ├── package.json
│   └── vite.config.ts
├── supabase/
│   └── migrations/            # 3 PostgreSQL enterprise migrations
├── docs/
│   └── ENTERPRISE_GAP_AUDIT.md # 40-capability enterprise readiness audit
└── README.md
```

---

## Local Setup

### Prerequisites

- **Python 3.10+** (with `pip` and `virtualenv`)
- **Node.js 18+** (with `npm`)
- **PostgreSQL 14+** (local or Supabase connection string)

### 1. Clone the Repository

```bash
git clone https://github.com/vivek-rg/RECONCILE.git
cd RECONCILE
```

### 2. Configure Environment

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

---

## Environment Variables

Edit `.env` to supply database and LLM credentials:

```ini
# Database Connections
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/reconcile_db
DATABASE_URL_SYNC=postgresql://postgres:postgres@localhost:5432/reconcile_db

# Groq API Keys (Supports comma-separated keys for automatic failover)
GROQ_API_KEYS=gsk_key1,gsk_key2,gsk_key3
GROQ_MODEL=llama-3.3-70b-versatile

# Security
SECRET_KEY=enterprise-procurement-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

---

## Running Backend

```bash
cd backend
python -m venv reco
source reco/bin/activate
pip install -r requirements.txt

# Run database migrations and seed deterministic data
python seed_enterprise.py

# Start FastAPI development server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## Running Frontend

```bash
cd frontend
npm install
npm run dev
```

The application will be accessible at `http://localhost:5173`.

---

## Running Tests

Run the complete 76-test suite using pytest:

```bash
cd backend
source reco/bin/activate
PYTHONPATH=. pytest tests/ -v
```

All 76 tests execute in ~4 seconds, validating:
- Illegal state machine transition rejections
- PO full lifecycle progression
- Decision ledger creation and timeline explainability
- Seller sandboxing and margin insulation
- Adversarial prompt injection defense
- Groq failure fallback to deterministic math
- Floating-point financial edge cases
- 5-tier risk dependency graph blast radius
- Cross-tenant buyer/seller access isolation

---

## Production Build

```bash
cd frontend
npm run build
```

Compiles the production bundle with zero TypeScript errors into `frontend/dist`.

---

## Demo Accounts

All accounts use password: `123`

| Role | Email | Organization | Type |
|---|---|---|---|
| **Procurement Admin** | `admin@gmail.com` | Apex Consumer Electronics | Buyer |
| **Buyer Lead** | `buyer@gmail.com` | Apex Mobile Technologies | Buyer |
| **Seller 1 (RAM)** | `seller1@gmail.com` | Semicon Precision India | Seller |
| **Seller 2 (Display)** | `seller2@gmail.com` | OptoDisplay Tech Ltd | Seller |
| **Seller 3 (Camera)** | `seller3@gmail.com` | SensorFab Microelectronics | Seller |

---

## Flagship Demo

1. **Buyer Persona Login**: Log in as `buyer@gmail.com`.
2. **Component Intelligence**: Navigate to **Component Intelligence**; inspect the 16GB LPDDR5 RAM module and inventory buffers.
3. **RFQ Broadcast**: Click **Broadcast RFQ to Seller Agents**; observe normalized quotes autonomously generated by seller agents.
4. **MCDA & OR-Tools Optimization**: View the quotation matrix; run **OR-Tools Optimization** to generate an allocation plan.
5. **Agent Negotiation**: Initiate negotiation on quote terms; observe automated multi-round counteroffers bounded by margin floors.
6. **Award & Decision Ledger**: Award the quotation; review the automatically generated **Decision Ledger** entry detailing candidate trade-offs.
7. **PO & Carrier Dispatch**: Advance the PO through state machine stages to `in_transit`.
8. **Seller Persona Switch**: Switch to `seller1@gmail.com` in the header; verify access to private catalog, internal costs, and awarded POs, while competitor data remains inaccessible.
9. **Scenario Simulation**: In **Scenario Simulator**, run a +15% price shock and observe deterministic volume reallocation.
10. **Risk Graph**: In **Risk Dependency Graph**, simulate a supplier disruption to visualize the full blast radius.

---

## AI Safety

1. **Deterministic Containment**: LLMs are never granted direct write access to database records, state fields, or financial ledgers.
2. **Sanitized Prompt Injection Defense**: Untrusted vendor messages are stripped of instruction capabilities; commercial values are parsed through deterministic extraction.
3. **Sandbox Isolation**: Seller agents compute quotes within their own tenant environment; margin floors and cost structures are never leaked to the buyer agent.

---

## Demo Data Disclaimer

All supplier names, pricing tiers, contract records, logistics manifests, and financial transactions included in the seed scripts are synthetic approximations designed to simulate realistic enterprise procurement workflows.

---

## Roadmap

- [x] Multi-tenant buyer and seller organization architecture
- [x] Dual-engine architecture (LLM + Google OR-Tools MILP)
- [x] State-machine workflow engine with transition audit history
- [x] Procurement Decision Ledger with candidate trade-off explainability
- [x] Multi-tier risk dependency graph with blast radius modeling
- [x] Deterministic 4-way commercial financial reconciliation
- [x] Master data quality scanner and continuous integrity audit
- [x] Adversarial prompt injection defense and Groq multi-key failover
- [ ] Integration connectors for live SAP S/4HANA OData services
- [ ] Webhook push subscriptions for external carrier tracking events

---

## Academic Context

RECONCILE builds upon foundational literature in multi-agent systems, supply chain management, and algorithmic game theory:
- *Multi-Attribute Combinatorial Auctions for Procurement* (Bichler et al.)
- *Mixed-Integer Linear Programming for Multi-Echelon Supply Chains* (Simchi-Levi et al.)
- *Policy-as-Code and Formal Verification in Distributed Systems* (DeTreville et al.)

---

## Contributors

- **Sohan** — Lead Architect & Full-Stack Systems Engineer
- **Google DeepMind Antigravity Team** — AI Systems & Agent Architecture Guidance
