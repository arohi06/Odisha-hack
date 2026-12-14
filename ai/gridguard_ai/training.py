from datetime import datetime, timedelta
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from .feature_engineering import FEATURE_NAMES, extract_features
from .evaluation import metrics


def labels_for(events: list[dict], cutoff: datetime, days: int = 90) -> int:
    return int(any(cutoff <= e["started_at"] < cutoff + timedelta(days=days) and e["category"].lower() in {"breakdown", "corrective"} for e in events))


def matrix(records: list[dict], cutoff: datetime):
    x = np.array([[extract_features(r["events"], cutoff)[name] for name in FEATURE_NAMES] for r in records], dtype=float)
    y = np.array([labels_for(r["events"], cutoff) for r in records], dtype=int)
    return x, y


def train_demo(records: list[dict]):
    train_cutoff = datetime(2025, 12, 1)
    validation_cutoff = datetime(2026, 3, 1)
    train_x, train_y = matrix(records, train_cutoff)
    val_x, val_y = matrix(records, validation_cutoff)
    models = {"baseline": DummyClassifier(strategy="prior"), "logistic": make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000, random_state=17))}
    comparison = {}
    fitted = {}
    for name, model in models.items():
        if name == "logistic" and len(set(train_y)) < 2:
            continue
        model.fit(train_x, train_y)
        score = model.predict_proba(val_x)[:, list(model.classes_).index(1)] if 1 in model.classes_ else np.zeros(len(val_y))
        comparison[name] = metrics(val_y, score)
        fitted[name] = model
    chosen = max(comparison, key=lambda name: (comparison[name]["average_precision"], name == "baseline"))
    return fitted[chosen], chosen, {"label": "SYNTHETIC PIPELINE CHECK ONLY — NOT HACKATHON PERFORMANCE", "validation_cutoff": validation_cutoff.isoformat(), "comparison": comparison, "selected": chosen}
