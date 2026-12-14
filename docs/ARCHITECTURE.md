# Architecture and model

The React application serves seven navigation pages and a transformer detail route. In production, FastAPI serves the built pages and assets and handles same-origin requests under `/api`. In development, Vite proxies requests to the same API on port 8000.

```mermaid
flowchart TD
    Generator["Synthetic generator"] --> Histories["Transformer, loading, and maintenance CSVs"]
    Histories --> Features["Pre-cutoff features"]
    Features --> Model["Baseline and logistic regression"]
    Model --> Outputs["Predictions, plans, and model report"]
    Histories --> Repository["Validated CSV repository"]
    Outputs --> Repository
    Repository --> API["FastAPI"]
    API --> React["React workspace"]
    React -->|Review update| API
    API -->|Save transition| Repository
```

## Training and explanations

The generator creates a fictional fleet, loading snapshots, maintenance histories and a binary synthetic target. Features include age, capacity, loading, event counts, recent maintenance, condition and observation keywords. The scoring snapshot uses observations before June 1, 2026. An asset-level, stratified 75/25 split evaluates a prior-rate baseline and class-weighted logistic regression with scaling fit on the training split. The selection rule compares holdout average precision and retains the baseline on a tie. The same holdout guides selection, so its metrics measure demonstration mechanics and are not an independent estimate of generalization.

The selected fitted model scores the entire fleet. The UI scales the 0–1 model score to 0–100. Tied raw scores share the same score and sort by transformer ID. The High band includes the top 20% by rank, Medium extends through the top 50%, and the rest are Low. Rank boundaries round up. If history is missing, scoring uses documented defaults and returns a Limited coverage flag.

Transformer explanations list observed signals and up to three of the largest positive logistic-regression contributions above 0.05 to the model log-odds. Contributions are each standardized feature value multiplied by its fitted coefficient. Observed signals are facts from the synthetic history. They do not establish causality. The generated plan uses the band and coverage to choose an action and timeframe.

## Maintenance persistence

FastAPI validates payloads and serializes reads and writes within one process. A write validates the expected status and transition, writes a temporary CSV, and replaces the previous plans file. Clients can use the expected status to detect stale updates. Run one Uvicorn worker with a writable data directory. The workspace is a loopback demo with reviewer attribution and no user accounts or built-in audit log.
