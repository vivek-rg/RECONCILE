# RECONCILE v3 — Architectural Specification

## 1. Executive Summary & Positioning

**RECONCILE** is a policy-governed decision and execution engine designed specifically for MSME (Micro, Small, and Medium Enterprise) manufacturers.

- **What it is**: A decision + execution layer above a manufacturer's existing (often informal — WhatsApp, Excel, email) procurement operations.
- **How it works**:
  - Deterministic mathematical algorithms (Google OR-Tools MILP, MCDA scoring, z-score outlier detection) evaluate signals and optimize sourcing allocations.
  - Large Language Models (Claude) handle communication tasks: drafting concise RFQs (<60 words), parsing unstructured vendor replies into structured JSON with confidence scoring, and synthesizing grounded <40-word justifications.
  - Policy rules govern automated actions, while high-impact changes strictly require human authorization.
  - All transactions write to this project's PostgreSQL database; external ERP integration is represented as a clean stub interface.
- **Honest Scoping**: Demand forecasting with XGBoost and ML-based Isolation Forest anomaly detection are explicitly categorized as ROADMAP items. The active MVP utilizes deterministic rules and statistical z-score checks.

---

## 2. The 4 Justified Agents

```mermaid
graph TD
    Trigger[Disruption / Price Shock / Delay / Surge] --> Supervisor[Supervisor Agent]
    Supervisor --> Monitoring[Monitoring Agent]
    Monitoring -->|Affected POs + VaR + Priority| Sourcing[Sourcing Agent]
    Sourcing -->|Constrained MILP Allocation + MCDA| Reasoning[Reasoning Agent]
    Reasoning -->|RFQ Dispatch + Reply Parsing + Grounded Explanation| Policy[Policy Engine]
    Policy -->|Auto-Proceed or Human Approval| Execution[Execution & PO Generator]
    Execution --> Audit[Immutable Audit Log]
```

### Agent Roles & Boundaries:

1. **`supervisor_agent.py`**
   - **Responsibility**: Orchestrates the end-to-end pipeline deterministically.
   - **Flow**: Disruption Event $\to$ Monitoring Agent $\to$ Sourcing Agent $\to$ Reasoning Agent $\to$ Policy Engine.
   - **Boundary**: Does not perform scoring or optimization calculations. Records timestamped entries to `audit_log` at each phase transition.

2. **`monitoring_agent.py`**
   - **Responsibility**: Detects anomalies, evaluates geographic and supplier concentration, and calculates Value-at-Risk (VaR).
   - **Components**: Wraps `intelligence/risk_engine.py`, `intelligence/impact_analysis.py`, and `intelligence/anomaly_check.py`.
   - **Boundary**: Zero LLM invocations. Does not write to `recommendations`.

3. **`sourcing_agent.py`**
   - **Responsibility**: Filters eligible suppliers, enforces contract/geographic constraints, scores candidates via MCDA, and executes Google OR-Tools MILP constrained allocation.
   - **Components**: Wraps `optimization/mcda_scoring.py` and `optimization/sourcing_optimizer.py`.
   - **Boundary**: Zero LLM invocations. Excludes backup vendors inside the disruption blast radius. Evaluates switching cost vs expected savings.

4. **`reasoning_agent.py`**
   - **Responsibility**: Generates natural language RFQ messages (<60 words), parses free-text supplier replies into structured JSON with confidence scores, and drafts grounded <40-word justifications.
   - **Boundary**: The LLM never invents, estimates, or recalculates numeric scores, prices, lead times, or risk values. Always cites deterministic values provided by the Sourcing Agent.

---

## 3. Optimization Core (Google OR-Tools MILP)

The sourcing problem is formulated as a Mixed-Integer Linear Program (MILP):

$$\min \sum_{i \in \text{POs}} \sum_{j \in \text{Suppliers}} \left( \text{Price}_{i,j} + \text{SwitchingCost}_{i,j} + \text{RiskPenalty}_{j} \right) \cdot x_{i,j}$$

### Constraints:
1. **Demand & Allocation Completeness**:
   $$\sum_{j} x_{i,j} = \text{OrderQuantity}_i \quad \forall i$$
2. **Supplier Capacity**:
   $$\sum_{i} x_{i,j} \le \text{Capacity}_j \cdot y_j \quad \forall j$$
3. **Contract Minimum / Maximum Order Quantities**:
   $$x_{i,j} \ge \text{MOQ}_j \cdot y_{i,j} \quad \text{and} \quad x_{i,j} \le \text{MaxOQ}_j \cdot y_{i,j}$$
4. **Geographic Common-Cause Risk Elimination**:
   $$x_{i,j} = 0 \quad \text{if } \text{Distance}(j, \text{DisruptionCenter}) \le \text{Radius}_{\text{disruption}}$$
5. **Switching Cost Hurdle**:
   $$\text{If } \Delta \text{Cost} + \text{SwitchingCost} \ge \text{BaselineCost}, \quad \text{Return "No Action"}$$

---

## 4. Single Source of Truth: PostgreSQL Schema

| Table | Purpose | Provenance Labels |
|---|---|---|
| `suppliers` | Supplier profiles, capacities, location, reliability | `real_pilot`, `real_directory`, `synthetic` |
| `products` | Normalized items / SKUs and units of measure | Normal master data |
| `supplier_products` | Unit prices, lead times, capacity, MOQ per supplier/SKU | `synthetic`, `real_pilot` |
| `purchase_orders` | Active and historical purchase orders | `synthetic`, `real_pilot` |
| `purchase_order_items` | Line items with quantities and unit prices | Linked to PO |
| `inventory` | Warehouse stock levels and safety stock thresholds | `synthetic`, `real` |
| `contracts` | Master terms: min/max order quantity, exclusivity | `synthetic`, `real_pilot` |
| `disruption_events` | Weather, price shocks, shipment delays, demand surges | `real`, `synthetic` |
| `affected_orders` | Impact links between disruptions and purchase orders | Computed |
| `recommendations` | MILP action allocations, score breakdowns, LLM text | Computed |
| `actions` | Approval status, authorized stakeholder, execution result | Audit state |
| `audit_log` | Immutable trail of rule firings, agent steps, approvals | System generated |
| `rfq_messages` | Dispatched RFQ messages, vendor replies, parsed JSON | `real`, `simulated_reply` |

---

## 5. Security, Governance & Gating

- **Auto-Proceed Rule**: Action is executed automatically if expected savings $< \text{ConfiguredThreshold}$ AND the backup supplier is pre-approved / known.
- **Mandatory Human Approval**: Triggered if savings $\ge \text{Threshold}$, or supplier is unvetted, or any contract condition is violated.
- **No Unauthorized Database Writes**: The code layer strictly forbids writing to `purchase_orders` without an approved action or auto-proceed clearance.
