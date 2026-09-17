# RECONCILE: AI-Driven Autonomous Supply Chain Intelligence, Optimization & Automation Platform

![RECONCILE Platform](https://img.shields.io/badge/Status-Production%20Ready-emerald?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=for-the-badge)
![Google OR-Tools](https://img.shields.io/badge/Optimization-Google%20OR--Tools%20(MILP)-orange?style=for-the-badge)
![React](https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript%20%2B%20Tailwind-61dafb?style=for-the-badge)
![Tests](https://img.shields.io/badge/Pytest-84%20Passed%20(100%25)-success?style=for-the-badge)

---

## 1. Executive Overview

**RECONCILE** operates as an intelligent continuous decision and execution layer over enterprise supply chain infrastructure (ERP, WMS, TMS, and Procurement). Rather than relying on passive dashboarding or unstructured generative AI hallucinations, RECONCILE utilizes mathematical **Mixed-Integer Linear Programming (MILP)**, **rigorous statistical forecasting**, a **deterministic multi-agent state graph**, and **enterprise governance enforcement** to autonomously detect disruptions, optimize sourcing allocations, and trigger simulated downstream enterprise executions.

```mermaid
graph LR
    subgraph SENSE["1. SENSE: Ingestion & Signals"]
        A1[ERP Connector: POs, BOMs]
        A2[WMS / TMS: Stock, Dwell]
        A3[External Disruption Signals]
    end

    subgraph REASON["2. REASON: Multi-Agent Graph"]
        B1[360° Supplier Scoring]
        B2[Holt-Winters Demand & SS]
        B3[Blast-Radius Impact Engine]
        B4[OR-Tools MILP Solver]
        B5[8-Point Grounded Reasoning]
    end

    subgraph GOVERN["3. GOVERN: Governance & Approvals"]
        C1[Corporate Policies & Caps]
        C2[Strategy Alternatives A/B/C]
        C3[Human-in-the-Loop Sign-Off]
    end

    subgraph ACT["4. ACT: Simulated Execution"]
        D1[SAP PO Creation / Splitting]
        D2[Ariba RFQ Dispatch]
        D3[TMS Air Freight Rerouting]
        D4[WMS Safety Stock Sync]
    end

    subgraph LEARN["5. LEARN: Audit & Reconciliation"]
        E1[Immutable Audit Trail]
        E2[Predicted vs Actual Savings]
        E3[Solver Weight Calibration]
    end

    SENSE --> REASON
    REASON --> GOVERN
    GOVERN --> ACT
    ACT --> LEARN
    LEARN -.->|Continuous Feedback Loop| SENSE
```

---

## 2. Full-Stack Layer Architecture

### Layer 1: Ingestion & Connectors (`app.integrations`)
- **Simulated ERP Connector**: Ingests Purchase Orders, Master Supply Agreements, Contracts, and Bills of Materials (BOM).
- **Simulated WMS Connector**: Real-time stock on hand, allocated quantities, safety stock buffers, and warehouse capacities.
- **Simulated TMS Connector**: In-transit freight tracking, port dwell times, carrier shipping corridors, and bill of lading milestones.
- **Signals Connector**: Live ingestion of geopolitical tariffs, port congestions, raw material price surges, and severe weather warnings.

### Layer 2: Knowledge Model & 360° Digital Profiles (`app.models`, `app.services.supplier_profile`)
- **22 Realistic Global Suppliers** spanning North America, EMEA, and APAC across 5 manufacturing tiers.
- **55 Normalized SKUs** across 5 categories (Semiconductors, High-Voltage Battery Cells, Precision Mechanics, Passives/Optics, Packaging).
- **Dynamic 360° Supplier Scoring**: Financial Health ($20\%$), Operational Reliability ($25\%$), Geopolitical Risk ($20\%$), Quality PPM ($15\%$), ESG Score ($10\%$), and Lead Time Variance ($10\%$).

### Layer 3: Analytical & Statistical Engines (`app.engines`)
- **Risk Engine**: 7 risk vectors (Financial, Lead-Time, Quality Defect, Geopolitical, Single-Source, Natural Disaster, Regulatory).
- **Opportunity Engine**: Identifies supplier switching rebates, multi-sourcing volume discounts, and inventory holding savings.
- **Demand & Inventory Engine**: Holt-Winters double exponential smoothing with $95\%$ confidence bounds and Statistical Safety Stock calculation:
  $$SS = Z \times \sqrt{L \cdot \sigma_D^2 + D^2 \cdot \sigma_L^2}$$
  $$\text{Reorder Point (ROP)} = D \cdot L + SS$$
- **Impact Analysis Engine**: Traceable blast-radius calculations across all supply chain disruption scenarios.

### Layer 4: Mathematical Optimization Engine (`app.engines.optimization`)
- **Google OR-Tools MILP (SCIP / CBC / GLOP)** with binary decision variables ($y_s \in \{0, 1\}$) and continuous quantity allocations ($x_{s,p} \ge 0$).
- **Multi-Objective Formulation**:
  $$\min \quad w_1 \sum_{s,p} \text{Cost}_{s,p} \cdot x_{s,p} + w_2 \sum_s \text{Risk}_s \cdot x_{s,p} + w_3 \sum_s \text{LeadTime}_s \cdot x_{s,p}$$
- **Enterprise Hard Constraints**:
  1. **Demand Satisfaction**: $\sum_s x_{s,p} = \text{Demand}_p$
  2. **Supplier Monthly Capacity**: $\sum_p x_{s,p} \le \text{Capacity}_s \cdot y_s$
  3. **Minimum Order Quantity (MOQ)**: $x_{s,p} \ge \text{MOQ}_s \cdot y_s$
  4. **Single-Source Cap**: $x_{s,p} \le 0.65 \cdot \text{Demand}_p$

### Layer 5: Deterministic Multi-Agent Layer (`app.agents`)
- **Data Agent**: Gathers live inventory, supplier capacity, open POs, and disruption signals.
- **Risk Agent**: Computes compound multi-vector risk scores and propagates blast radius.
- **Planning Agent**: Evaluates safety stock buffers and projects demand timelines and runway days.
- **Sourcing Agent**: Discovers alternative qualified suppliers and verifies MOQ boundaries.
- **Optimization Agent**: Runs OR-Tools MILP to solve multi-objective Pareto frontiers across weight profiles.
- **Reasoning Agent**: Synthesizes structured **8-point grounded explanations** (Trigger, Root Cause, Analytical Findings, Constraints, Proposed Strategy, Financial Impact, Risk Impact, Verification Steps) with zero hallucination.
- **Supervisor Orchestrator**: Deterministic state graph coordinating the agents sequentially.

### Layer 6: Recommendation & Strategy Synthesis (`app.services.recommendation_service`)
- Generates 3 distinct candidate alternatives for every scenario:
  - **Strategy A (Recommended - Balanced)**: Optimal multi-criteria Pareto trade-off.
  - **Strategy B (Aggressive Cost Savings)**: Maximizes unit price discounts under higher concentration.
  - **Strategy C (Maximum Resilience & Speed)**: Minimizes lead times and geographic risk via certified domestic/regional vendors.

### Layer 7: Enterprise Governance & Human Approvals (`app.policies`, `app.services.approval_service`)
- Enforces corporate governance policies: $\le 65\%$ allocation cap, $\$150\text{k}$ autonomous threshold, minimum supplier diversity ($\ge 2$ suppliers for critical SKUs).
- Reviewer workflows with explicit override justification tracking and audit signatures.

### Layer 8: Simulated Downstream Execution (`app.services.execution_service`)
- Downstream transactions dispatched into simulated enterprise systems:
  - **ERP PO Creation**: Generates new `PurchaseOrder` & `PurchaseOrderItem` rows.
  - **ERP PO Splitting**: Adjusts quantities on active purchase orders.
  - **Vendor RFQ Dispatch**: Dispatches bid packages to simulated Coupa/Ariba networks.
  - **TMS Logistics Rerouting**: Issues expedited air-freight waybills around port closures.
  - **WMS Safety Stock Sync**: Recalibrates warehouse buffer stocks.

### Layer 9: Audit, Outcomes & Feedback Loop (`app.services.audit_service`)
- Immutable event stream capturing every state transition (`state_before` vs `state_after`).
- Predicted vs Actual outcome reconciliation (savings variance, realized OTIF %, decision cycle time).
- Stakeholder ratings (1 to 5 stars) and qualitative solver calibration suggestions.

### Layer 10: Interactive Frontend Dashboard (`frontend/src`)
- Built with React 18, TypeScript, Tailwind CSS, Lucide Icons, and Recharts.
- Complete responsive control center with Executive Dashboard, Scenario Simulator Workbench, Explainable Recommendations, Policy Approvals, Execution Trace, Audit Stream, and Supplier 360° Knowledge Base.

---

## 3. Four Core Demonstration Scenarios

| # | Scenario | Trigger Condition | Blast Radius & Disruption Impact | Autonomous Optimization & Execution |
|---|---|---|---|---|
| 1 | **Supplier Price Shock** | $+25\%$ price hike on strategic semiconductor supplier (`SUP-001`). | Unit cost inflation from $\$480$ to $\$600$, impacting open POs. | Discovers second-sources (`SUP-002`, `SUP-005`), solves MILP allocation, saves $\$30\text{k}+$, updates SAP POs. |
| 2 | **Supplier Disruption** | Typhoon shuts down Port of Kaohsiung & Taiwan fab for 30 days. | Complete stockout risk on critical automotive MCUs in 18 days. | Reroutes volume to backup European/US suppliers, books direct air freight via TMS, expands WMS safety stock buffer by $15\%$. |
| 3 | **Demand Surge** | $+45\%$ unexpected spike in enterprise battery cell orders. | Warehouse inventory depleted in 11 days; single vendor capacity breached. | Solves multi-vendor capacity matrix with binary MOQ constraints; splits order across 3 battery suppliers. |
| 4 | **Supplier Concentration** | $82\%$ of annual microcontroller volume locked to single supplier. | High supply chain vulnerability violating corporate $\le 65\%$ single-source cap. | Shifts volume to qualified secondary vendors (`SUP-002`, `SUP-005`), reducing network risk by $14.5\text{ pts}$ while maintaining profit margins. |

---

## 4. Models & Datasets Reference

### Mathematical & AI Decision Models
- **Google OR-Tools Mixed-Integer Linear Programming (MILP)**: Multi-objective bounded allocation with integer activation variables.
- **Holt-Winters Double Exponential Smoothing**: Level + trend statistical demand forecasting with $95\%$ confidence bounds.
- **Statistical Safety Stock & ROP**: Standard deviation demand and lead-time buffering.
- **360° Supplier Scoring**: Weighted multi-factor financial, operational, ESG, and quality scoring.
- **7-Vector Compound Risk Engine**: Quantifies multidimensional supply risk.
- **8-Point Grounded Reasoning Agent**: Explainable deterministic justification synthesizer.

### Embedded Enterprise Datasets
- **22 Global Suppliers**: Spanning 5 tiers (Strategic, Preferred, Standard, Backup, Ancillary) and 3 regions (North America, APAC, EMEA).
- **55 Normalized SKUs**: Across Semiconductors, Battery Cells, Precision Machining, Passives/Optics, Packaging.
- **7 Facility Locations**: Central warehouses, regional hubs, gigafactories, and maritime ports.
- **90-Day Demand History**: Daily time series per SKU with weekday peaks and stochastic variations.
- **Enterprise Contracts & Open POs**: Master agreements and 15 multi-line open purchase orders.
- **External Signals**: Typhoon alerts, port congestion, raw material spikes, and environmental import tariffs.
- **Corporate Governance Policies**: Allocation caps, spend thresholds, supplier diversity, and risk limits.

---

## 5. API Endpoints Reference

The FastAPI backend exposes 35+ fully typed REST endpoints under `/api/v1`:

```
GET    /api/v1/health                          - System health and layer diagnostic check
GET    /api/v1/suppliers                       - List 22 suppliers with 360° profile metrics
GET    /api/v1/suppliers/{id}                  - Get comprehensive supplier digital profile
GET    /api/v1/products                        - List 55 normalized SKUs & inventory levels
GET    /api/v1/risks                           - Query detected multi-vector risk events
GET    /api/v1/opportunities                   - List switching & diversification opportunities
GET    /api/v1/demand/forecast/{product_id}    - Holt-Winters demand forecast with 95% confidence intervals
GET    /api/v1/inventory/safety-stock/{id}     - Statistical safety stock and reorder points
POST   /api/v1/impact/analyze                  - Traceable blast-radius calculation
POST   /api/v1/optimization/solve              - Direct Google OR-Tools MILP optimizer solve
POST   /api/v1/agents/orchestrate              - Execute multi-agent supervisor orchestrator
GET    /api/v1/recommendations                 - List optimization recommendations with filters
GET    /api/v1/recommendations/{id}            - Inspect 8-point reasoning & candidate alternatives
POST   /api/v1/recommendations/{id}/select-alternative - Switch active strategy (A, B, or C)
POST   /api/v1/recommendations/generate        - Autonomous multi-agent solve & recommendation creation
GET    /api/v1/policies                        - List active corporate governance rules
POST   /api/v1/policies/evaluate/{rec_id}      - Exhaustive policy evaluation on recommendation
GET    /api/v1/approvals/pending               - List recommendations awaiting human review
POST   /api/v1/approvals/{rec_id}/approve      - Submit executive approval with policy overrides
POST   /api/v1/approvals/{rec_id}/reject       - Submit rejection with documented rationale
POST   /api/v1/executions/execute/{rec_id}     - Trigger simulated downstream ERP/WMS/TMS execution
GET    /api/v1/executions                      - List historical execution batches
GET    /api/v1/executions/{id}                 - Granular downstream transaction item trace
GET    /api/v1/audit/logs                      - Query immutable event audit trail
GET    /api/v1/audit/timeline/{type}/{id}      - Complete chronological entity lifecycle timeline
POST   /api/v1/audit/outcomes                  - Record realized post-implementation metrics
GET    /api/v1/audit/outcomes/analytics        - Global predicted vs actual savings reconciliation
POST   /api/v1/audit/feedback                  - Capture stakeholder rating & model calibration advice
```

---

## 6. Quickstart & Local Setup

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm

### 1. Backend Setup
```bash
cd backend
pip install -r requirements.txt

# Seed database with realistic supply chain dataset
python -m app.core.seed

# Run automated test suite (84 tests, 100% pass)
python -m pytest

# Start FastAPI server on port 8000
python -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install

# Start Vite development server
npm run dev
```

- **Frontend Dashboard**: [http://localhost:5173](http://localhost:5173)
- **API Documentation (Swagger UI)**: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)

---

## 7. Automated Test Suite Verification

| Test Suite Module | Tests Count | Result |
|---|---|---|
| Ingestion & Connectors (`test_connectors_and_ingest_api.py`, `test_ingestion_service.py`) | 11 | **PASSED** |
| Knowledge Layer & 360° Profiles (`test_suppliers_products_api.py`, `test_supplier_profile_service.py`) | 10 | **PASSED** |
| Risk & Opportunities (`test_risks_opportunities_api.py`, `test_risk_and_opportunity_engines.py`) | 9 | **PASSED** |
| Demand & Inventory Engine (`test_demand_inventory_api.py`, `test_demand_and_inventory_engines.py`) | 9 | **PASSED** |
| Impact Analysis Engine (`test_impact_api.py`, `test_impact_engine.py`) | 9 | **PASSED** |
| OR-Tools MILP Optimizer (`test_optimization_api.py`, `test_optimization_engine.py`) | 6 | **PASSED** |
| Multi-Agent Orchestrator (`test_supervisor_orchestration_api.py`, `test_agents.py`) | 6 | **PASSED** |
| Recommendation Layer (`test_recommendations_api.py`, `test_recommendation_service.py`) | 3 | **PASSED** |
| Policy & Governance Engine (`test_policies_and_approvals_api.py`, `test_policy_engine.py`) | 4 | **PASSED** |
| Simulated Downstream Execution (`test_executions_api.py`, `test_execution_service.py`) | 2 | **PASSED** |
| Audit, Outcomes & Feedback (`test_audit_outcomes_api.py`, `test_audit_service.py`) | 3 | **PASSED** |
| Database Seed & Skeleton (`test_database_seed.py`, `test_models.py`, `test_skeleton.py`) | 8 | **PASSED** |
| End-to-End Full Lifecycle Scenarios (`test_e2e_full_lifecycle.py`) | 4 | **PASSED** |
| **TOTAL TEST SUITE** (26 Test Modules) | **84 Tests** | **100% PASSED** |

---

## 8. License

Proprietary enterprise prototype developed under the RECONCILE Supply Chain Autonomous Intelligence Architecture.
