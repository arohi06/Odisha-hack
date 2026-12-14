"""Synthetic-only CSV modeling pipeline. No official PS04 schema or results are used."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
import json
import math
from typing import Any

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .evaluation import metrics

AS_OF = date(2026, 6, 1)
FEATURES = (
    "age_years", "capacity_kva", "avg_loading_pct", "peak_loading_pct",
    "maintenance_count", "fault_count", "corrective_count", "days_since_maintenance",
    "open_issues", "poor_condition", "fair_condition", "overheating_mentions", "oil_leak_mentions",
)
LABEL = "DEMO / SYNTHETIC DATA"


def feature_rows(transformers: list[dict], loading: list[dict], maintenance: list[dict]) -> list[dict]:
    """Build pre-cutoff asset features from validated, consistently keyed rows."""
    by_load: dict[str, list[dict]] = defaultdict(list)
    by_maint: dict[str, list[dict]] = defaultdict(list)
    for row in loading:
        if date.fromisoformat(row["observed_on"]) < AS_OF:
            by_load[row["transformer_id"]].append(row)
    for row in maintenance:
        if date.fromisoformat(row["occurred_on"]) < AS_OF:
            by_maint[row["transformer_id"]].append(row)
    result = []
    for asset in transformers:
        asset_id = asset["transformer_id"]
        loads = by_load[asset_id]
        events = by_maint[asset_id]
        last = max((date.fromisoformat(event["occurred_on"]) for event in events), default=None)
        notes = " ".join(event["observation"].lower() for event in events)
        features = {
            "age_years": float(AS_OF.year - int(asset["installation_year"])),
            "capacity_kva": float(asset["capacity_kva"]),
            "avg_loading_pct": float(np.mean([float(row["loading_pct"]) for row in loads])) if loads else 0.0,
            "peak_loading_pct": max((float(row["peak_loading_pct"]) for row in loads), default=0.0),
            "maintenance_count": float(len(events)),
            "fault_count": float(sum(event["category"] == "Fault" for event in events)),
            "corrective_count": float(sum(event["category"] == "Corrective" for event in events)),
            "days_since_maintenance": float((AS_OF - last).days) if last else 730.0,
            "open_issues": float(sum(event["status"] == "Open" for event in events)),
            "poor_condition": float(asset["condition"] == "Poor"),
            "fair_condition": float(asset["condition"] == "Fair"),
            "overheating_mentions": float(notes.count("overheating")),
            "oil_leak_mentions": float(notes.count("oil leak")),
        }
        result.append({"transformer_id": asset_id, "features": features, "has_loading": bool(loads), "has_history": bool(events), "synthetic_label": int(asset["synthetic_fault_label"])})
    return result


def _metric_values(labels: np.ndarray, scores: np.ndarray) -> dict[str, float | None]:
    return {key: round(value, 4) if value is not None else None for key, value in metrics(labels, scores).items()}


def train_and_evaluate(rows: list[dict]) -> tuple[Any, dict]:
    """A transformer-level holdout verifies mechanics; metrics are synthetic only."""
    x = np.array([[row["features"][name] for name in FEATURES] for row in rows], dtype=float)
    y = np.array([row["synthetic_label"] for row in rows], dtype=int)
    if len(rows) < 20 or set(y) != {0, 1} or np.bincount(y).min() < 4:
        raise ValueError("Synthetic training needs at least 20 assets and at least four examples per class")
    train_idx, test_idx = train_test_split(np.arange(len(rows)), test_size=0.25, random_state=31, stratify=y)
    baseline = DummyClassifier(strategy="prior").fit(x[train_idx], y[train_idx])
    logistic = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced", random_state=31)).fit(x[train_idx], y[train_idx])
    comparison = {}
    for name, model in (("prior_rate_baseline", baseline), ("logistic_regression", logistic)):
        scores = model.predict_proba(x[test_idx])[:, 1]
        comparison[name] = _metric_values(y[test_idx], scores)
    # The baseline is retained when the more complex model cannot beat it on AP.
    chosen_name = "logistic_regression" if comparison["logistic_regression"]["average_precision"] > comparison["prior_rate_baseline"]["average_precision"] else "prior_rate_baseline"
    model = logistic if chosen_name == "logistic_regression" else baseline
    report = {
        "label": "SYNTHETIC DEMO METRICS — NOT REAL-WORLD OR PS04 PERFORMANCE",
        "model_version": "demo-csv-v1",
        "as_of": AS_OF.isoformat(),
        "training_assets": int(len(train_idx)),
        "validation_assets": int(len(test_idx)),
        "comparison": comparison,
        "selected": chosen_name,
        "limitations": ["Synthetic labels and records are fictional", "Ranking scores are not calibrated failure probabilities", "Holdout validates pipeline mechanics only"],
    }
    return model, report


def _factor_strings(row: dict, model: Any) -> list[str]:
    features = row["features"]
    observed = []
    if features["peak_loading_pct"] >= 100:
        observed.append(f"Peak loading {features['peak_loading_pct']:.0f}%")
    if features["fault_count"]:
        observed.append(f"Historical fault records: {int(features['fault_count'])}")
    if features["open_issues"]:
        observed.append(f"Open maintenance issues: {int(features['open_issues'])}")
    if features["overheating_mentions"]:
        observed.append(f"Overheating observations: {int(features['overheating_mentions'])}")
    if features["oil_leak_mentions"]:
        observed.append(f"Oil leak observations: {int(features['oil_leak_mentions'])}")
    if features["poor_condition"]:
        observed.append("Recorded condition: Poor")
    if not row["has_history"]:
        observed.append("No maintenance history available")
    if not row["has_loading"]:
        observed.append("No loading records available")
    if hasattr(model, "named_steps"):
        scaled = model.named_steps["standardscaler"].transform(np.array([[features[name] for name in FEATURES]]))[0]
        contributions = scaled * model.named_steps["logisticregression"].coef_[0]
        positive = sorted(((name, value) for name, value in zip(FEATURES, contributions) if value > 0.05), key=lambda pair: -pair[1])[:3]
        names = {"age_years": "Age", "capacity_kva": "Capacity", "avg_loading_pct": "Average loading", "peak_loading_pct": "Peak loading", "maintenance_count": "Maintenance frequency", "fault_count": "Historical faults", "corrective_count": "Corrective work", "days_since_maintenance": "Time since maintenance", "open_issues": "Open issues", "poor_condition": "Poor recorded condition", "fair_condition": "Fair recorded condition", "overheating_mentions": "Overheating notes", "oil_leak_mentions": "Oil leak notes"}
        modeled = [f"Model contributor: {names[name]} ({features[name]:.0f})" for name, _ in positive]
        return (modeled + [f"Observed: {item}" for item in observed[:4]]
                or ["No strong positive model contribution or observed risk signal"])
    return [f"Observed: {item}" for item in observed[:6]] or ["No strong observed risk signal in available synthetic records"]


def score_assets(rows: list[dict], model: Any) -> list[dict]:
    x = np.array([[row["features"][name] for name in FEATURES] for row in rows], dtype=float)
    scores = model.predict_proba(x)[:, 1]
    ordered = sorted(zip(rows, scores), key=lambda pair: (-float(pair[1]), pair[0]["transformer_id"]))
    output = []
    for rank, (row, raw) in enumerate(ordered, 1):
        score = float(raw)
        band = "High" if rank <= math.ceil(len(rows) * 0.2) else "Medium" if rank <= math.ceil(len(rows) * 0.5) else "Low"
        factors = _factor_strings(row, model)
        quality = "Limited" if not row["has_history"] or not row["has_loading"] else "Available"
        output.append({"transformer_id": row["transformer_id"], "risk_score": f"{score:.12f}", "risk_category": band, "rank": rank, "factors_json": json.dumps(factors), "data_quality": quality, "source_kind": "SYNTHETIC_DEMO_DATA"})
    return output


def make_plans(predictions: list[dict]) -> list[dict]:
    plans = []
    for prediction in predictions:
        factors = json.loads(prediction["factors_json"])
        band = prediction["risk_category"]
        action = "Engineer inspection and review of fault evidence" if band == "High" else "Review loading and maintenance history" if band == "Medium" else "Continue routine review"
        if prediction["data_quality"] == "Limited":
            action = "Verify missing records; consider field inspection"
        plans.append({"plan_id": f"DEMO-PLAN-{prediction['rank']:04d}", "transformer_id": prediction["transformer_id"], "priority": band, "action": action, "reason": factors[0] if factors else "Synthetic ranking review", "suggested_timeframe": "Within 7 days" if band == "High" else "Within 30 days" if band == "Medium" else "Next routine cycle", "status": "Pending", "reviewed_by": "", "updated_at": AS_OF.isoformat(), "source_kind": "SYNTHETIC_DEMO_DATA"})
    return plans


def exploratory_summary(transformers: list[dict], loading: list[dict], maintenance: list[dict]) -> dict:
    return {"source_kind": "synthetic", "transformer_count": len(transformers), "loading_record_count": len(loading), "maintenance_record_count": len(maintenance), "maintenance_categories": dict(Counter(row["category"] for row in maintenance)), "regions": dict(Counter(row["region"] for row in transformers))}
