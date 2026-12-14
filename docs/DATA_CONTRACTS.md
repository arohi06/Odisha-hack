# Synthetic data contracts

All demo data lives in `demo_data`. CSVs have headers, are UTF-8 encoded, and label every row `SYNTHETIC_DEMO_DATA` in the `source_kind` column. All record dates use YYYY-MM-DD. The model report carries the JSON source marker `synthetic`.

| File | Primary key | Contents |
| --- | --- | --- |
| transformers.csv | transformer_id | Name, region, installation year, capacity in kVA, condition and binary synthetic training label |
| loading_records.csv | record_id | Transformer ID, observation date, loading and peak loading as percentages |
| maintenance_records.csv | record_id | Transformer ID, event date, category, observation and open/closed status |
| risk_predictions.csv | transformer_id | Relative 0–1 score, band, unique fleet rank, JSON string array of factors and coverage |
| maintenance_plans.csv | plan_id | Transformer ID, priority, action, reason, suggested timeframe, workflow status, reviewer and update date |
| model_report.json | One report | Model selection, cutoff, holdout metrics and exploratory counts |

The repository checks columns and row shapes, unique keys, valid transformer references, exactly one prediction and plan per transformer, contiguous unique ranks, matching priorities and risk bands, and valid explanation and report structures. Missing history can produce an empty history response for an individual transformer. The model represents absent loading as zero and absent maintenance recency as 730 days and flags Limited coverage.

The generator trains and scores before writing results. Run regeneration with the backend stopped when targeting the live data folder. Subsequent reviewer changes live only in the extracted plans CSV. A full regeneration recreates all plans as Pending.
