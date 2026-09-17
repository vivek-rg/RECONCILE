# RECONCILE (v3) — Policy-Governed Decision Engine for MSME Manufacturers

![RECONCILE Platform](https://img.shields.io/badge/Architecture-v3--Clean-emerald?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=for-the-badge)
![Optimization](https://img.shields.io/badge/Optimization-Google%20OR--Tools%20(MILP)-orange?style=for-the-badge)
![LLM](https://img.shields.io/badge/LLM-Claude%20(Structured%20Output)-purple?style=for-the-badge)
![Frontend](https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript%20%2B%20Tailwind-61dafb?style=for-the-badge)

---

## 1. Executive Summary & Positioning

**RECONCILE** continuously checks whether an MSME manufacturer's current sourcing strategy still holds against real-world signals — severe weather disruptions, price shocks, demand surges, and shipment delays. When it doesn't, Reconcile discovers, ranks, and negotiates corrective sourcing options through **deterministic mathematical optimization** and **LLM-assisted communication**, executing only what an authorized human stakeholder or strict governance policy approves.

### What RECONCILE Is (and Isn't):
- **Decision + Execution Layer**: Operates directly above a manufacturer's existing (often informal — WhatsApp, Excel, email) procurement process.
- **Deterministic Core**: The LLM **never** invents or estimates numeric scores, prices, lead times, or risk metrics. All ranking and allocation is performed by deterministic code (MCDA scoring, statistical z-score checks, and Google OR-Tools MILP).
- **Communication & Grounded Explanation**: The LLM drafts concise RFQs (<60 words), parses unstructured vendor replies into validated JSON with confidence scoring, and generates short justifications (<40 words) strictly referencing calculated numbers.
- **Single Source of Truth**: PostgreSQL database with rigorous `data_provenance` tracking (`real_pilot`, `real_directory`, `synthetic`, `real`, `simulated`, `simulated_reply`).
- **Honest Scoping**: External ERP integration is provided as an architectural stub. Complex ML models (XGBoost demand forecasting, Isolation Forest) are explicitly marked as ROADMAP items and replaced in the MVP by robust statistical z-score methods.

---

## 2. The 4-Agent Architecture

```mermaid
graph TD
    Trigger[Disruption Signal / Shock / Surge / Delay] --> Supervisor[Supervisor Agent]
    Supervisor --> Monitoring[Monitoring Agent]
    Monitoring -->|Affected POs + VaR + Priority| Sourcing[Sourcing Agent]
    Sourcing -->|OR-Tools MILP + MCDA Scoring| Reasoning[Reasoning Agent]
    Reasoning -->|RFQ Dispatch + Reply Parsing + Grounded Explanation| Policy[Policy Engine]
    Policy -->|Auto-Proceed or Human Review| Execution[PO Generator & Notifier]
    Execution --> Audit[Immutable Audit Trail]
```

### The 4 Justified Agents:
1. **`supervisor_agent.py`**: Deterministic state machine coordinating the pipeline and logging all state transitions.
2. **`monitoring_agent.py`**: Watches signal feeds (weather, webhooks, CSV uploads), detects anomalies via z-score checks, and computes Value-at-Risk (VaR).
3. **`sourcing_agent.py`**: Filters backup candidates, eliminates common-cause blast-radius risks, evaluates contract constraints, scores options via MCDA, and solves the constrained multi-PO MILP allocation.
4. **`reasoning_agent.py`**: Claude structured JSON communication agent for RFQ drafting, vendor reply parsing, and grounded narrative justification.

---

## 3. Four Core Demonstration Scenarios

| # | Scenario | Trigger Source | Detection & Blast Radius | Optimization & Governance Execution |
|---|---|---|---|---|
| 1 | **Severe Weather & Port Closure** *(Flagship)* | Open-Meteo Live API / Disruption Feed | Identifies affected packaging suppliers in storm zone; calculates stockout risk and VaR. | Excludes suppliers in storm zone; reallocates volume across backup suppliers via OR-Tools MILP; dispatches WhatsApp/Email RFQs; requests human approval. |
| 2 | **Supplier Price Shock** | Webhook / Price Ingestion | $+25\%$ sudden price hike flagged via z-score anomaly check. | Re-optimizes sourcing matrix; verifies switching costs vs savings; auto-proceeds or flags for human approval. |
| 3 | **Shipment Delay** | Logistics Status Signal | In-transit delay of $+14$ days jeopardizing production schedule. | Finds rapid-lead-time regional secondary suppliers; solves safety stock buffer reallocation. |
| 4 | **Demand Surge** | Order Intake Spike | $+40\%$ surge exceeding primary supplier monthly capacity. | Splits order across multiple qualified suppliers subject to binary MOQ and capacity limits. |

---

## 4. Repository Structure

```
reconcile/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── db/ (session.py, base.py, migrations/)
│   │   ├── models/ (supplier.py, product.py, purchase_order.py, inventory.py, disruption_event.py, recommendation.py, action.py, audit_log.py)
│   │   ├── schemas/
│   │   ├── api/ (routes_suppliers.py, routes_events.py, routes_recommendations.py, routes_whatif.py, routes_dashboard.py, routes_admin.py)
│   │   ├── integration/ (csv_ingest.py, webhook_listener.py, weather_client.py, disruption_feed.py, erp_connector_stub.py)
│   │   ├── intelligence/ (risk_engine.py, impact_analysis.py, anomaly_check.py)
│   │   ├── optimization/ (sourcing_optimizer.py, mcda_scoring.py, constraints.py)
│   │   ├── agents/ (supervisor_agent.py, monitoring_agent.py, sourcing_agent.py, reasoning_agent.py)
│   │   ├── policy/ (policy_engine.py, policy_rules.py)
│   │   ├── messaging/ (whatsapp_client.py, email_client.py, rfq_generator.py, reply_parser.py)
│   │   ├── execution/ (po_generator.py, notifier.py)
│   │   ├── audit/ (audit_log.py)
│   │   └── policy_lookup/ (contract_lookup.py)
│   ├── seed/ (seed_synthetic.py, seed_real_suppliers.py)
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── pages/ (Dashboard.tsx, Suppliers.tsx, Recommendations.tsx, WhatIf.tsx, AuditTrail.tsx)
│       ├── components/ (RecommendationCard.tsx, RiskHeatmap.tsx, SupplierProfile.tsx, ApprovalActions.tsx, DataProvenanceBadge.tsx)
│       ├── lib/api.ts
│       └── App.tsx
├── infra/ (docker-compose.yml, Dockerfile.backend, Dockerfile.frontend, .env.example)
└── docs/ (architecture.md, api-contract.md, data-provenance.md, evaluation-summary.md)
```

---

## 5. Quickstart & Execution

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose (optional for containerized deployment)

### 1. Backend Setup
```bash
cd backend
pip install -r requirements.txt

# Seed realistic packaging category baseline data
python -m seed.seed_synthetic

# Run comprehensive test suite
pytest -v

# Start FastAPI dev server
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

- **Frontend Application**: [http://localhost:5173](http://localhost:5173)
- **Interactive OpenAPI Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
