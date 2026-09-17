# RECONCILE v3 — API Contract Specification

Base URL: `/api/v1`

## 1. Suppliers & Knowledge Base
- `GET /api/v1/suppliers`
  - Query parameters: `provenance`, `category`, `status`
  - Returns: Array of `SupplierResponse` (id, name, category, location, lat, lng, capacity, status, reliability_score, data_provenance, created_at)
- `GET /api/v1/suppliers/{id}`
  - Returns: `SupplierDetailResponse` (with linked products, pricing, lead time, contract terms, historical POs)
- `GET /api/v1/products`
  - Returns: Array of `ProductResponse` (id, name, category, unit_of_measure)

## 2. Signal Sources & Disruption Events
- `GET /api/v1/events`
  - Query parameters: `type`, `severity`, `limit`
  - Returns: Array of `DisruptionEventResponse`
- `POST /api/v1/events/webhook`
  - Body: `{ source: string, type: string, supplier_id?: string, price_change_pct?: number, capacity_change_pct?: number, raw_payload: object }`
  - Returns: `DisruptionEventResponse`
- `POST /api/v1/events/feed`
  - Ingests curated disruption news items tagged `data_provenance='real'`
- `POST /api/v1/events/weather-poll`
  - Triggers Open-Meteo severe weather check near supplier coordinates
- `POST /api/v1/ingest/csv`
  - Multipart upload for supplier catalogues or PO updates

## 3. Impact & Risk Intelligence
- `POST /api/v1/intelligence/impact`
  - Body: `{ event_id: string }`
  - Returns: `{ event_id, affected_orders_count, total_value_at_risk, days_until_stockout, priority_score }`
- `POST /api/v1/intelligence/anomaly-check`
  - Body: `{ supplier_id: string, product_id: string, new_price: number, new_lead_time: number }`
  - Returns: `{ is_price_anomaly: boolean, price_z_score: number, is_lead_time_anomaly: boolean, lead_time_z_score: number }`

## 4. Optimization & Recommendations
- `POST /api/v1/recommendations/pipeline`
  - Body: `{ event_id: string }`
  - Triggers 4-agent workflow (Supervisor $\to$ Monitoring $\to$ Sourcing $\to$ Reasoning $\to$ Policy)
  - Returns: `RecommendationResponse` (id, event_id, action_json, score_breakdown_json, expected_cost, expected_savings, explanation_text, status)
- `GET /api/v1/recommendations`
  - Query parameters: `status`, `event_id`
  - Returns: Array of `RecommendationResponse`
- `GET /api/v1/recommendations/{id}`
  - Returns: Full details of recommendation including RFQ messages, MCDA scores, and contract lookup checks

## 5. Governance & Approvals
- `POST /api/v1/approvals/{id}/approve`
  - Body: `{ approved_by: string, comment?: string }`
  - Executes PO draft generation and records `actions` & `audit_log`
- `POST /api/v1/approvals/{id}/reject`
  - Body: `{ rejected_by: string, reason: string }`
  - Marks recommendation rejected and writes to `audit_log`

## 6. What-If Simulation Workbench
- `POST /api/v1/what-if/simulate`
  - Body: `{ scenario_type: string, supplier_id?: string, price_delta_pct?: number, lead_time_delta_days?: number, demand_surge_pct?: number }`
  - Returns: Simulated allocation, cost delta, risk delta without persisting to primary tables

## 7. Audit Trail & Evaluation
- `GET /api/v1/audit/logs`
  - Query parameters: `event_id`, `recommendation_id`, `actor`, `limit`
  - Returns: Chronological array of `AuditLogEntry`
- `GET /api/v1/dashboard/summary`
  - Returns: Summary stats (total VaR, total savings identified, open disruptions, pending approvals, supplier count by provenance)
