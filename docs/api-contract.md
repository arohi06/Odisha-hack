# API Contract — Predictive Maintenance of Distribution Transformers

> **Status:** Draft (Phase 2)  
> **Base URL (local dev):** `http://127.0.0.1:8000`  
> **CORS default:** `http://localhost:5173` (Vite dev server)

---

## Domain & Decision-Support Rules

- **Prediction Horizon:** Predictions are always evaluated for **one active horizon at a time** (`horizon_days`, default `90` days, configurable via `.env`). Results from different horizons are never mixed in the same ranking list.
- **Meaning of `risk_score`:** A normalized float in `[0.0, 1.0]` representing **relative attention priority** within the active `horizon_days` window. Higher values indicate higher priority for field inspection; `risk_score` is **not** a guaranteed failure probability.
- **Risk Bands:** Assigned exclusively by the backend from configurable thresholds (default: `low` `< 0.4`, `medium` `>= 0.4` and `< 0.7`, `high` `>= 0.7`). The frontend must not compute or override risk bands or sort order.
- **Stub / Demo Labelling:** While stub adapters are active, responses include `is_demo: true` and `model_version: "stub-0.1"`. These scores are illustrative only.
- **Privacy:** No consumer-identifying data (names, street addresses, phone numbers, or meter numbers) is accepted or returned by any endpoint.
- **Human-Review Disclaimer:** Every prediction response includes a `disclaimer` field:
  > *"Decision support only. Risk scores and recommended checks are advisory and do not represent a guaranteed failure or an approved work order. Human engineering review is required before scheduling maintenance."*

---

## Contract Change Rules

Any change to a shared field name, type, query parameter, endpoint path, or response/error shape **must be announced to Nidhi (DB), Arohi (AI/ML), and Namit (Frontend) before merging** so all four layers stay aligned.

---

## Standard Error Format

All `4xx` and `5xx` errors return this exact JSON envelope:

```json
{
  "error": {
    "code": "TRANSFORMER_NOT_FOUND",
    "message": "Transformer 'TX-999' was not found.",
    "details": {
      "transformer_id": "TX-999"
    }
  }
}
```

Common error codes:
- `404` — `TRANSFORMER_NOT_FOUND`, `PREDICTION_NOT_FOUND`, `NOT_FOUND`
- `422` — `VALIDATION_ERROR` (details contains sanitized field locations and messages)
- `503` — `AI_SERVICE_UNAVAILABLE`, `DATABASE_UNAVAILABLE`, `SERVICE_UNAVAILABLE`
- `500` — `INTERNAL_SERVER_ERROR` (no stack traces exposed)

---

## Endpoints

### 1. `GET /health`

Check whether the API is running and inspect its version.

- **Parameters:** None
- **Status Codes:** `200 OK`
- **Example Response (`200`):**

```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

---

### 2. `GET /transformers`

List distribution transformers with pagination, filtering, and sorting.

- **Query Parameters:**
  - `page` (int, default `1`, min `1`)
  - `page_size` (int, default `20`, min `1`, max `100`)
  - `risk_band` (optional: `"low" | "medium" | "high"`)
  - `location` (optional string, case-insensitive substring or exact area code match)
  - `search` (optional string, matches `transformer_id` or `location`)
  - `sort_by` (optional: `"transformer_id" | "capacity_kva" | "age_years" | "load_pct" | "maintenance_count" | "last_maintenance_date"`, default `"transformer_id"`)
  - `sort_order` (optional: `"asc" | "desc"`, default `"asc"`)
- **Status Codes:** `200 OK`, `422 Validation Error`, `503 Service Unavailable`
- **Example Response (`200`):**

```json
{
  "items": [
    {
      "transformer_id": "TX-001",
      "location": "AREA-NORTH-04",
      "capacity_kva": 250.0,
      "age_years": 14.5,
      "load_pct": 88.2,
      "maintenance_count": 3,
      "last_maintenance_date": "2025-08-19",
      "work_notes": "Minor oil weep noted on HV bushing.",
      "failure_history": "None recorded",
      "risk_band": "high",
      "is_demo": true
    }
  ],
  "total": 18,
  "page": 1,
  "page_size": 20,
  "is_demo": true
}
```

---

### 3. `GET /transformers/{transformer_id}`

Fetch full attributes plus available loading history and maintenance history for one transformer.

- **Path Parameters:**
  - `transformer_id` (string, e.g. `"TX-001"`)
- **Status Codes:** `200 OK`, `404 Transformer Not Found`, `503 Service Unavailable`
- **Example Response (`200`):**

```json
{
  "transformer_id": "TX-001",
  "location": "AREA-NORTH-04",
  "capacity_kva": 250.0,
  "age_years": 14.5,
  "load_pct": 88.2,
  "maintenance_count": 3,
  "last_maintenance_date": "2025-08-19",
  "work_notes": "Minor oil weep noted on HV bushing.",
  "failure_history": "None recorded",
  "risk_band": "high",
  "is_demo": true,
  "loading_history": [
    {
      "recorded_at": "2026-11-15T12:00:00Z",
      "load_pct": 88.2,
      "kva": 220.5
    }
  ],
  "maintenance_history": [
    {
      "performed_at": "2025-08-19",
      "work_type": "Preventive Inspection",
      "notes": "Checked oil level and tightened LV terminals."
    }
  ]
}
```

---

### 4. `POST /predictions/run`

Trigger a prediction batch through the AI adapter, assign risk bands, and store the ranked batch.

- **Request Body (optional JSON):**

```json
{
  "transformer_ids": ["TX-001", "TX-002"],
  "horizon_days": 90
}
```
  - Both fields are optional. Omitting `transformer_ids` (or sending an empty body `{}`) scores all transformers. Omitting `horizon_days` uses the server's configured `HORIZON_DAYS`.
- **Status Codes:** `200 OK`, `422 Validation Error`, `503 AI or Database Service Unavailable`
- **Example Response (`200`):**

```json
{
  "run_id": "run-20261209-103000",
  "count": 2,
  "horizon_days": 90,
  "generated_at": "2026-12-09T10:30:00Z",
  "model_version": "stub-0.1",
  "is_demo": true,
  "disclaimer": "Decision support only. Risk scores and recommended checks are advisory and do not represent a guaranteed failure or an approved work order. Human engineering review is required before scheduling maintenance."
}
```

---

### 5. `GET /predictions/rankings`

Return ranked transformer predictions from the latest prediction run, sorted by `risk_score` descending (ties broken by `transformer_id` ascending).

- **Query Parameters:**
  - `risk_band` (optional: `"low" | "medium" | "high"`)
  - `limit` (optional int, min `1`, max `100`)
- **Status Codes:** `200 OK`, `422 Validation Error`
- **Example Response (`200` when a run exists):**

```json
{
  "items": [
    {
      "rank": 1,
      "prediction_id": "run-20261209-103000-TX-001",
      "transformer_id": "TX-001",
      "risk_score": 0.84,
      "risk_band": "high",
      "horizon_days": 90,
      "top_factors": [
        { "factor": "high_load_pct", "contribution": 0.42 },
        { "factor": "transformer_age", "contribution": 0.25 }
      ],
      "recommended_checks": [
        "Verify loading and load trend",
        "Inspect for oil leakage"
      ],
      "generated_at": "2026-12-09T10:30:00Z",
      "model_version": "stub-0.1",
      "is_demo": true,
      "disclaimer": "Decision support only. Risk scores and recommended checks are advisory and do not represent a guaranteed failure or an approved work order. Human engineering review is required before scheduling maintenance."
    }
  ],
  "total": 1,
  "horizon_days": 90,
  "run_id": "run-20261209-103000",
  "message": null,
  "is_demo": true,
  "disclaimer": "Decision support only. Risk scores and recommended checks are advisory and do not represent a guaranteed failure or an approved work order. Human engineering review is required before scheduling maintenance."
}
```

- **Example Response (`200` when no run exists yet):**

```json
{
  "items": [],
  "total": 0,
  "horizon_days": 90,
  "run_id": null,
  "message": "No prediction run exists yet. Call POST /predictions/run to generate rankings.",
  "is_demo": true,
  "disclaimer": "Decision support only. Risk scores and recommended checks are advisory and do not represent a guaranteed failure or an approved work order. Human engineering review is required before scheduling maintenance."
}
```

---

### 6. `GET /predictions/{id}`

Fetch a single prediction with its contributing factors and recommended checks.

- **Path Parameters:**
  - `id` (string: `prediction_id`, e.g. `"run-20261209-103000-TX-001"`)
- **Status Codes:** `200 OK`, `404 Prediction Not Found`
- **Example Response (`200`):**

```json
{
  "prediction_id": "run-20261209-103000-TX-001",
  "transformer_id": "TX-001",
  "risk_score": 0.84,
  "risk_band": "high",
  "horizon_days": 90,
  "generated_at": "2026-12-09T10:30:00Z",
  "top_factors": [
    { "factor": "high_load_pct", "contribution": 0.42 },
    { "factor": "transformer_age", "contribution": 0.25 }
  ],
  "recommended_checks": [
    "Verify loading and load trend",
    "Inspect for oil leakage"
  ],
  "model_version": "stub-0.1",
  "is_demo": true,
  "disclaimer": "Decision support only. Risk scores and recommended checks are advisory and do not represent a guaranteed failure or an approved work order. Human engineering review is required before scheduling maintenance."
}
```
