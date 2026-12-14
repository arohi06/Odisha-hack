"""Model scoring, separate from training and persistence."""
from datetime import datetime
import numpy as np
from .feature_engineering import FEATURE_NAMES, extract_features


def predict_scores(model, records: list[dict], cutoff: datetime):
    x = np.array([[extract_features(r["events"], cutoff)[name] for name in FEATURE_NAMES] for r in records], dtype=float)
    return model.predict_proba(x)[:, list(model.classes_).index(1)] if 1 in model.classes_ else np.zeros(len(records))
