"""Deterministic synthetic records, fully separate from future official storage."""
import argparse
from datetime import datetime, timedelta
from pathlib import Path
import csv
import json
import random


def generate(seed: int = 17, count: int = 80) -> list[dict]:
    rng = random.Random(seed)
    start = datetime(2025, 1, 1)
    records = []
    for i in range(count):
        asset_id = f"DEMO-DT-{i + 1:04d}"
        propensity = rng.random()
        events = []
        for j in range(rng.randrange(0, 12)):
            day = rng.randrange(0, 516)
            category = rng.choices(["Breakdown", "Corrective", "Preventive"], weights=[1 + 4 * propensity, 2 + 3 * propensity, 5], k=1)[0]
            events.append({"external_id": f"DEMO-N-{i + 1:04d}-{j + 1:02d}", "started_at": start + timedelta(days=day), "category": category, "work_note": f"SYNTHETIC {category.lower()} work note for interface testing."})
        records.append({"external_id": asset_id, "events": sorted(events, key=lambda e: e["started_at"])})
    return records


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"Refusing to create empty CSV: {path.name}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def generate_csv_demo(output_dir: Path | None = None, seed: int = 2027, count: int = 150) -> dict:
    """Generate five fictional CSVs and a synthetic-only model report."""
    from gridguard_ai.demo_csv import exploratory_summary, feature_rows, make_plans, score_assets, train_and_evaluate

    if not 40 <= count <= 9999:
        raise ValueError("Choose between 40 and 9999 assets")
    output_dir = output_dir or Path(__file__).resolve().parents[1] / "demo_data"
    rng = random.Random(seed)
    transformers: list[dict] = []
    loading: list[dict] = []
    maintenance: list[dict] = []
    capacities = (100, 160, 200, 250, 315, 500, 630)
    regions = ("Coastal North", "Central Plains", "Western Hills", "Southern Grid")
    month_starts = ("2025-12-01", "2026-01-01", "2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01")
    for index in range(count):
        asset_id = f"DEMO-TX-{index + 1:04d}"
        age = rng.randint(1, 29)
        capacity = rng.choice(capacities)
        region = rng.choice(regions)
        condition = rng.choices(("Good", "Fair", "Poor"), weights=(48, 36, 16))[0]
        base_loading = rng.uniform(43, 116) + (8 if condition == "Poor" else 0)
        monthly = []
        for month_index, day in enumerate(month_starts):
            value = max(18.0, min(145.0, base_loading + rng.gauss(0, 8) + 3 * month_index))
            peak = min(165.0, value + rng.uniform(5, 25))
            monthly.append(peak)
            loading.append({"record_id": f"DEMO-LOAD-{index + 1:04d}-{month_index + 1:02d}", "transformer_id": asset_id, "observed_on": day, "loading_pct": round(value, 1), "peak_loading_pct": round(peak, 1), "source_kind": "SYNTHETIC_DEMO_DATA"})
        event_count = rng.randint(0, 9)
        fault_count = 0
        open_count = 0
        for event_index in range(event_count):
            category = rng.choices(("Preventive", "Corrective", "Fault"), weights=(56, 31, 13 + (12 if condition == "Poor" else 0)))[0]
            fault_count += category == "Fault"
            status = "Open" if rng.random() < (0.24 if category != "Preventive" else 0.04) else "Closed"
            open_count += status == "Open"
            observation = rng.choice(("Routine visual inspection", "Oil leak observed", "Terminal overheating observed", "Loose connection checked", "Insulation condition reviewed"))
            occurred = (datetime(2025, 1, 1) + timedelta(days=rng.randint(0, 510))).date().isoformat()
            maintenance.append({"record_id": f"DEMO-MAINT-{index + 1:04d}-{event_index + 1:02d}", "transformer_id": asset_id, "occurred_on": occurred, "category": category, "observation": f"SYNTHETIC DEMO DATA — {observation}", "status": status, "source_kind": "SYNTHETIC_DEMO_DATA"})
        latent = -2.7 + 0.052 * age + 0.025 * (max(monthly) - 90) + 0.52 * fault_count + 0.35 * open_count + (0.7 if condition == "Poor" else 0)
        likelihood = 1 / (1 + pow(2.718281828, -latent))
        # This is an invented development label, never a real failure outcome.
        synthetic_label = int(rng.random() < likelihood)
        transformers.append({"transformer_id": asset_id, "name": f"Demo transformer {index + 1:04d}", "region": region, "installation_year": 2026 - age, "capacity_kva": capacity, "condition": condition, "synthetic_fault_label": synthetic_label, "source_kind": "SYNTHETIC_DEMO_DATA"})
    features = feature_rows(transformers, loading, maintenance)
    model, report = train_and_evaluate(features)
    predictions = score_assets(features, model)
    plans = make_plans(predictions)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in (("transformers.csv", transformers), ("loading_records.csv", loading), ("maintenance_records.csv", maintenance), ("risk_predictions.csv", predictions), ("maintenance_plans.csv", plans)):
        _write_csv(output_dir / name, rows)
    report["eda"] = exploratory_summary(transformers, loading, maintenance)
    report["source_kind"] = "synthetic"
    (output_dir / "model_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return {"source_kind": "synthetic", "assets": count, "output_dir": str(output_dir), "files": 6}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=generate_csv_demo.__doc__)
    parser.add_argument("--output-dir", type=Path, help="Defaults to the bundled demo_data directory")
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--count", type=int, default=150)
    args = parser.parse_args()
    print(generate_csv_demo(args.output_dir, args.seed, args.count))
