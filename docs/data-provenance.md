# RECONCILE v3 — Data Provenance Standards

## 1. Principles

To maintain scientific integrity, enterprise transparency, and defensibility, **every dataset, supplier record, purchase order, signal, and demo result must carry an unambiguous `data_provenance` label**.

Under no circumstance should synthetic or simulated data render in the UI or report without clear labeling.

---

## 2. Standard Provenance Taxonomy

| Provenance Label | Allowed Scope | Definition |
|---|---|---|
| `real_pilot` | `suppliers`, `supplier_products`, `contracts`, `purchase_orders` | Data directly provided by or consented to by real pilot MSME suppliers or manufacturing partners. |
| `real_directory` | `suppliers`, `supplier_products` | Public directory or verified industry catalogue records (e.g. verified coordinates, ISO certifications). |
| `real` | `disruption_events`, `rfq_messages` | Live telemetry from external sources: Open-Meteo severe weather observations, verified news items, or real WhatsApp/Email dispatches. |
| `synthetic` | `suppliers`, `products`, `supplier_products`, `purchase_orders`, `inventory` | Algorithmically generated realistic baseline data for reproducible seeding and offline benchmarking. |
| `simulated` | `disruption_events`, `actions`, `outcomes` | Synthetic scenario triggers (e.g. simulated +25% price shocks or synthetic delivery delay feedback). |
| `simulated_reply` | `rfq_messages` | Synthetic supplier replies used for repeatable test fixtures and demo replays when live vendors are offline. |

---

## 3. UI Display Requirements

1. Every supplier card and table row displays a `DataProvenanceBadge`:
   - `real_pilot` $\to$ Emerald badge with "Pilot Verified"
   - `real` / `real_directory` $\to$ Blue badge with "Real Signal / Directory"
   - `synthetic` $\to$ Gray badge with "Synthetic Baseline"
   - `simulated` / `simulated_reply` $\to$ Amber badge with "Simulated Scenario"
2. The UI never masks or omits provenance badges.
