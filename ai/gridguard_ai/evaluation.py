"""Evaluation of rankings on labelled, synthetic validation snapshots."""
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score


def metrics(y, score):
    order = np.argsort(-score, kind="stable")
    result = {"average_precision": float(average_precision_score(y, score)), "precision_at_20": float(y[order[:min(20, len(y))]].mean()), "recall_at_50": float(y[order[:min(50, len(y))]].sum() / max(1, y.sum()))}
    result["roc_auc"] = float(roc_auc_score(y, score)) if len(set(y)) == 2 else None
    return result
