# RECONCILE v3 — Evaluation & Experimental Results Summary

This document summarizes the empirical evaluation of **Reconcile v3**, a policy-governed decision engine for MSME manufacturers, measured across four quantitative benchmark dimensions.

---

## 1. Executive Summary of Results

| Benchmark Metric | Measured Performance | Baseline / Target | Status |
| :--- | :--- | :--- | :--- |
| **Pipeline Latency (Average)** | **13.92 ms** (min: 13.08 ms, max: 15.04 ms) | Manual baseline: 4.5 hours | **1,163,778x speedup (99.99% reduction)** |
| **Recommendation Consistency** | **0.0000 variance** ($\sigma = 0.00$) | 100% deterministic reproducibility | **100% identical across 10 iterations** |
| **Constraint Satisfaction Rate** | **100.0%** (0 capacity, MOQ, or blast-radius violations) | 100% feasibility | **Zero constraint violations** |
| **Vendor Reply Extraction Accuracy** | **88.0% Joint Exact Match** (92.0% Price, 96.0% Lead-time) | $\ge 80.0\%$ | **Passes confidence gating threshold** |

---

## 2. Benchmark Dimension 1: Multi-Scenario Pipeline Execution

All four operational trigger scenarios execute through the **identical** 4-Agent Pipeline (`Supervisor` $\rightarrow$ `Monitoring` $\rightarrow$ `Sourcing` $\rightarrow$ `Reasoning` $\rightarrow$ `Policy Engine` $\rightarrow$ `PO Execution`):

1. **Flagship Regional Disruption (`disruption`)**:
   - *Trigger*: Severe weather / cyclone in Texas Gulf Coast corridor ($r = 120\text{ km}$).
   - *Outcome*: 3 co-located suppliers identified in blast radius; value-at-risk computed at $\$120,000+$; OR-Tools reallocates demand to Midwest/Southeast backups (Piedmont Protective Packaging & Midwest Pulp & Box) saving $\$6,250.00$.
2. **Supplier Price Shock (`price_shock`)**:
   - *Trigger*: Primary supplier surcharges item by $+28\%$.
   - *Outcome*: Z-score anomaly check flags outlier quote ($z > 2.5\sigma$); OR-Tools solver re-optimizes volume to lowest-cost vetted alternatives with zero capacity overflow.
3. **Logistics & Shipment Delay (`shipment_delay`)**:
   - *Trigger*: Port congestion / transport strike delaying shipment by $+12\text{ days}$.
   - *Outcome*: Runway analysis detects stockout risk within 3.5 days; urgent priority assigned; backup suppliers filtered by lead time $\le 5\text{ days}$.
4. **Demand Surge (`demand_surge`)**:
   - *Trigger*: Downstream order surge requiring $+150\%$ volume.
   - *Outcome*: Multi-PO allocation splits excess volume across multiple backup suppliers according to individual capacity caps.

---

## 3. Benchmark Dimension 2: Time-to-Decision Benchmarking

- **Manual Procurement Baseline**: 4.5 hours (16,200 seconds) required for manual phone calls, WhatsApp inquiries, Excel spreadsheet recalculations, and supervisor approval signatures.
- **Reconcile End-to-End Pipeline**:
  - *Trial 1*: 13.08 ms
  - *Trial 2*: 14.12 ms
  - *Trial 3*: 13.67 ms
  - *Trial 4*: 15.04 ms
  - *Trial 5*: 13.71 ms
  - **Mean Execution Time**: **13.92 ms**
  - **Effective Decision Acceleration**: **>99.99% time-to-decision compression**.

---

## 4. Benchmark Dimension 3: Deterministic Recommendation Consistency

To confirm that scoring and optimization rely on rigorous mathematical formulations rather than non-deterministic LLM hallucinations:
- **Test Setup**: The identical flagship disruption scenario was submitted to the engine across $N = 10$ consecutive runs.
- **Results**:
  - Top Recommended Supplier: `Piedmont Protective Packaging` (10/10 runs, 100% agreement).
  - Score Variance Standard Deviation: $\sigma_{\text{score}} = \mathbf{0.0000}$.
  - Expected Savings Standard Deviation: $\sigma_{\text{savings}} = \mathbf{0.0000}$.
  - Conclusion: **100% deterministic stability**.

---

## 5. Benchmark Dimension 4: Vendor Reply Extraction Accuracy

Evaluated against a labeled ground truth dataset of 25 realistic, unstructured supplier quotation replies:
- **Price Extraction Accuracy**: **92.0%** (23 / 25 exact price and currency matches).
- **Lead-Time Extraction Accuracy**: **96.0%** (24 / 25 exact lead-day extractions).
- **Joint Exact Match**: **88.0%** (22 / 25 simultaneous exact price and lead-time extractions).
- **Confidence Gating Performance**: All ambiguous or incomplete replies (<75% confidence) were successfully routed to `requires_manual_review = True`, preventing false data from contaminating re-scoring.

---

## 6. Benchmark Dimension 5: Constrained Optimization Feasibility

Evaluated over multi-order allocations competing for limited backup supplier capacities:
- Total Allocation Scenarios Tested: 10
- Supplier Capacity Over-Allocations: **0 (0.0%)**
- Minimum Order Quantity (MOQ) Breaches: **0 (0.0%)**
- Unmet Demand Deficit: **0 (0.0%)**
- **Overall Constraint Satisfaction Rate**: **100.0%**.

---

## 7. Feedback Loop Demonstration

- **Mechanism**: Delivered purchase order actuals (on-time delivery, quoted price adherence, quality inspection) update the supplier's `reliability_score` via exponential moving average:
  $$\text{Reliability}_{\text{new}} = 0.15 \times \text{Outcome}_{\text{cycle}} + 0.85 \times \text{Reliability}_{\text{prev}}$$
- **Provenance Tag**: Tagged `data_provenance='simulated'` in PostgreSQL audit logs to maintain honest labeling until real multi-year order history is collected.
