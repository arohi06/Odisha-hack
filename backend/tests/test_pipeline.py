from datetime import datetime
import pytest
from scripts.synthetic_generator import generate
from gridguard_ai.feature_engineering import extract_features
from gridguard_ai.data_validation import InputMapping, validate_mapping
from gridguard_ai.training import train_demo
from gridguard_ai.predictions import predict_scores
from gridguard_ai.prediction_validation import validate_prediction_rows


MAPPING = InputMapping("id", "event", "candidate", "date", "category")


def test_mapping_rejects_duplicate_and_unknown_ids():
    with pytest.raises(ValueError, match="unique"):
        validate_mapping([{"id": "A"}, {"id": "A"}], [], MAPPING)
    with pytest.raises(ValueError, match="verified candidate mapping"):
        validate_mapping([{"id": "A"}], [{"event": "E", "candidate": "B", "date": "2026-01-01", "category": "X"}], MAPPING)


def test_features_exclude_future_events():
    events = [{"started_at": datetime(2026, 1, 1), "category": "Breakdown"}, {"started_at": datetime(2026, 7, 1), "category": "Corrective"}]
    features = extract_features(events, datetime(2026, 6, 1))
    assert features["history_count"] == 1
    assert features["corrective_count"] == 0


def test_synthetic_pipeline_mechanics():
    records = generate()
    model, selected, report = train_demo(records)
    scores = predict_scores(model, records, datetime(2026, 6, 1))
    assert len(scores) == len(records)
    assert all(0 <= score <= 1 for score in scores)
    assert report["label"].startswith("SYNTHETIC")
    assert selected in report["comparison"]


def test_prediction_validation_rejects_missing_and_nonfinite_scores():
    with pytest.raises(ValueError, match="exactly once"):
        validate_prediction_rows([("A", 0.5)], {"A", "B"})
    with pytest.raises(ValueError, match="finite"):
        validate_prediction_rows([("A", float("nan"))], {"A"})
    scores = validate_prediction_rows([("B", 0.5), ("A", 0.5)], {"A", "B"})
    assert scores["A"] > scores["B"]



def test_csv_generator_reproducible_and_valid(tmp_path):
    from scripts.synthetic_generator import generate_csv_demo
    from gridguard.csv_repository import CsvRepository
    generate_csv_demo(tmp_path / "a", seed=5, count=60)
    generate_csv_demo(tmp_path / "b", seed=5, count=60)
    for path in (tmp_path / "a").iterdir():
        assert path.read_bytes() == (tmp_path / "b" / path.name).read_bytes()
    ds = CsvRepository(tmp_path / "a").load()
    assert len(ds.transformers) == 60 and ds.report["label"].startswith("SYNTHETIC")
