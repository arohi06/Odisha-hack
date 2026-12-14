# API contracts

Open `/docs` on the running service for OpenAPI parameter details. JSON data responses carry `source_kind: "synthetic"`. CSV rows use the marker `SYNTHETIC_DEMO_DATA`.

| Method and path | Output and query options |
| --- | --- |
| GET `/health` | Status after loading and validating the bundled dataset |
| GET `/api/dashboard` | Fleet totals, bands, plan statuses, average latest loading, top risks and model snapshot |
| GET `/api/transformers` | Inventory with case-insensitive name/ID search, exact region and band filters, sorting and pagination |
| GET `/api/transformers/{transformer_id}` | Asset, dated loading and maintenance histories, plan and limitations |
| GET `/api/transformers/{transformer_id}/loading` | Loading records, oldest first |
| GET `/api/transformers/{transformer_id}/maintenance` | Maintenance records, newest first |
| GET `/api/transformers/{transformer_id}/explanation` | Score, evidence factors, data coverage and limitations |
| GET `/api/rankings` | Fleet rank order with name/ID search, band filter and pagination |
| GET `/api/maintenance-plans` | Plans in risk-rank order with name/ID search, status and priority filters, and pagination |
| PATCH `/api/maintenance-plans/{plan_id}` | Updated plan under `item`, including allowed next statuses |
| GET `/api/analytics` | Fleet band and region counts, loading and maintenance monthly trends, category counts, model report |
| GET `/api/model-runs` | Single bundled model report under `items` |
| GET `/api/settings` | Demo provenance, available regions, asset count and model version |
| GET `/api/export/{dataset_name}` | Complete CSV download for transformers, loading, maintenance, predictions or plans |

Paged responses use `items`, `total`, `page`, and `page_size`. Page numbers start at 1, and the default size is 20 with a range of 1–100. Requests beyond the last page return an empty `items` list. Inventory accepts `sort=risk_desc`, `risk_asc`, `id`, or `age_desc`. Risk bands and priorities accept High, Medium or Low.

Example update body:

```json
{
  "status": "Approved",
  "expected_status": "Pending",
  "reviewed_by": "Asha Rao"
}
```

| Current status | Allowed next statuses |
| --- | --- |
| Pending | Approved, Deferred |
| Approved | Scheduled, Deferred |
| Scheduled | Completed, Deferred |
| Deferred | Pending |
| Completed | None |

Unknown resources return 404. Invalid parameters or request bodies return 422. Invalid or stale transitions return 409. A missing or malformed dataset or failed persistence returns 503. Legacy authentication, candidates and recommendations routes have been retired.
