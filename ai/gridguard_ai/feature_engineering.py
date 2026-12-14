from datetime import datetime, timedelta

FEATURE_NAMES = ["history_count", "breakdown_count", "corrective_count", "preventive_count", "recent_count", "days_since_last", "has_history"]


def extract_features(events: list[dict], cutoff: datetime) -> dict[str, float]:
    prior = [e for e in events if e["started_at"] < cutoff]
    counts = {"breakdown": 0, "corrective": 0, "preventive": 0}
    for event in prior:
        category = str(event["category"]).lower()
        if category in counts:
            counts[category] += 1
    recent = sum(e["started_at"] >= cutoff - timedelta(days=90) for e in prior)
    last = max((e["started_at"] for e in prior), default=None)
    return {"history_count": float(len(prior)), "breakdown_count": float(counts["breakdown"]), "corrective_count": float(counts["corrective"]), "preventive_count": float(counts["preventive"]), "recent_count": float(recent), "days_since_last": float((cutoff - last).days) if last else 9999.0, "has_history": float(bool(prior))}
