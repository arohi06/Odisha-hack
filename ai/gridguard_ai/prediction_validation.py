"""General prediction validation; does not create a challenge submission."""
import math


def validate_prediction_rows(rows: list[tuple[str, float]], expected_ids: set[str]) -> dict[str, float]:
    ids = [candidate_id for candidate_id, _ in rows]
    if len(ids) != len(expected_ids) or set(ids) != expected_ids or len(ids) != len(set(ids)):
        raise ValueError("Predictions must contain each expected candidate exactly once")
    if any(not math.isfinite(score) for _, score in rows):
        raise ValueError("Prediction scores must be finite")
    # A tiny deterministic separation keeps ties distinct while preserving model order.
    ordered = sorted(rows, key=lambda item: (-item[1], item[0]))
    result = {}
    previous = math.inf
    for candidate_id, score in ordered:
        unique = min(score, math.nextafter(previous, -math.inf))
        result[candidate_id] = unique
        previous = unique
    return result
