# Cell ID changes

A cell ID should keep its meaning forever, because it is saved in orders, zones and reports.
When one has to change, it is written here with the day it went live, so old rows can be repaired.

## 1. Kolkata East (v0.3.0)

**Live since:** 19-12-2026 17:02 IST (all 7 services on 0.3.0; first 15:28)

| Service | Live on 0.3.0 since (IST) |
|---|---|
| lsp-api-middleware (writes pickup/drop grid of order requests) | 19-12-2026 16:51 |
| lsp-client-node-js | 19-12-2026 17:01 |
| lsp-agent-dispatch-manager | 19-12-2026 16:44 |
| lsp-agent-location-stream | 19-12-2026 15:28 |
| lsp-oms-service | 19-12-2026 17:01 |
| cancel-service-lsp | 19-12-2026 17:02 |
| ship-client | 19-12-2026 15:32 |
| utility-apis jobs (own grid copy, still write the old IDs) | not moved |

**What changed:** the strip lat 22.50 to 22.65, lng 88.42 to 88.55 moved from quadrant `NE` to the new quadrant `E`.
240 hexes shared the 15 IDs `CCU-NE-0009` to `CCU-NE-0023`; 233 of them now have their own `CCU-E-xxxx` ID.
No other ID changed, in Kolkata or any other city.

**Which rows are old style:** any row with one of those 15 IDs written before the service's time above.
The ID alone cannot be translated, since it stood for up to 16 places, and 7 of the 15 are still valid IDs today.

**How to repair:** recompute the ID from the row's own saved coordinates with gridkit 0.3.0 or later
(`get_cell_id(lat, lng)`). In `olap_db.fact_order_request`: `pickup_grid` from `pickup_lat, pickup_lng`,
`drop_grid` from `drop_lat, drop_lng`. Rows without coordinates cannot be repaired.
Running it twice is safe: a correct row gives the same ID again.

**Repaired:** not yet.
