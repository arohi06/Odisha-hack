"""Comprehensive API tests for the Predictive Maintenance backend."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from backend.core.config import Settings, get_settings
from backend.main import create_app
from backend.services.prediction_service import (
    RawPredictionResult,
    StubPredictionService,
    get_prediction_service,
)
from backend.services.ranking_service import RankingService, get_ranking_service
from backend.services.repository import InMemoryStubRepository, get_repository


@pytest.fixture()
def test_context() -> Generator[
    tuple[TestClient, InMemoryStubRepository, StubPredictionService, RankingService],
    None,
    None,
]:
    """Provide an isolated TestClient and fresh stub/ranking instances per test."""
    settings = Settings()
    repo = InMemoryStubRepository()
    pred_service = StubPredictionService(model_version=settings.model_version_stub)
    ranking_service = RankingService()

    app = create_app(settings=settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_prediction_service] = lambda: pred_service
    app.dependency_overrides[get_ranking_service] = lambda: ranking_service

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, repo, pred_service, ranking_service

    app.dependency_overrides.clear()


def _assert_error_shape(payload: dict, expected_code: str | None = None) -> None:
    """Assert the response follows {"error": {"code", "message", "details"}}."""
    assert "error" in payload
    err = payload["error"]
    assert isinstance(err["code"], str) and err["code"]
    assert isinstance(err["message"], str) and err["message"]
    assert "details" in err
    if expected_code is not None:
        assert err["code"] == expected_code


def test_health_ok(test_context) -> None:
    client, _, _, _ = test_context
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_list_transformers_pagination(test_context) -> None:
    client, _, _, _ = test_context
    page1 = client.get("/transformers?page=1&page_size=5")
    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["total"] == 18
    assert body1["page"] == 1
    assert body1["page_size"] == 5
    assert len(body1["items"]) == 5
    assert body1["is_demo"] is True

    page4 = client.get("/transformers?page=4&page_size=5")
    assert page4.status_code == 200
    assert len(page4.json()["items"]) == 3

    # page_size > 100 must return 422 in the standard error format
    invalid = client.get("/transformers?page=1&page_size=101")
    assert invalid.status_code == 422
    _assert_error_shape(invalid.json(), "VALIDATION_ERROR")


def test_list_transformers_filters_and_search(test_context) -> None:
    client, _, _, _ = test_context

    # Location filter
    loc_resp = client.get("/transformers?location=AREA-NORTH")
    assert loc_resp.status_code == 200
    loc_items = loc_resp.json()["items"]
    assert len(loc_items) > 0
    assert all("AREA-NORTH" in item["location"] for item in loc_items)

    # Search by transformer ID
    search_id = client.get("/transformers?search=TX-007")
    assert search_id.status_code == 200
    assert search_id.json()["total"] == 1
    assert search_id.json()["items"][0]["transformer_id"] == "TX-007"

    # Search by location text (case-insensitive)
    search_loc = client.get("/transformers?search=central")
    assert search_loc.status_code == 200
    assert search_loc.json()["total"] >= 1
    assert all("CENTRAL" in item["location"] for item in search_loc.json()["items"])

    # Risk band filter after running predictions
    run_resp = client.post("/predictions/run", json={})
    assert run_resp.status_code == 200
    high_resp = client.get("/transformers?risk_band=high")
    assert high_resp.status_code == 200
    high_items = high_resp.json()["items"]
    assert len(high_items) > 0
    assert all(item["risk_band"] == "high" for item in high_items)


def test_list_transformers_sort_order(test_context) -> None:
    client, _, _, _ = test_context
    resp = client.get("/transformers?sort_by=capacity_kva&sort_order=desc&page_size=20")
    assert resp.status_code == 200
    capacities = [item["capacity_kva"] for item in resp.json()["items"]]
    assert capacities == sorted(capacities, reverse=True)


def test_get_transformer_valid_and_invalid(test_context) -> None:
    client, _, _, _ = test_context

    ok_resp = client.get("/transformers/TX-001")
    assert ok_resp.status_code == 200
    detail = ok_resp.json()
    assert detail["transformer_id"] == "TX-001"
    assert isinstance(detail["loading_history"], list)
    assert isinstance(detail["maintenance_history"], list)
    assert len(detail["loading_history"]) > 0
    assert len(detail["maintenance_history"]) > 0

    # Nullable fields must not crash the API
    nullable_resp = client.get("/transformers/TX-008")
    assert nullable_resp.status_code == 200
    assert nullable_resp.json()["age_years"] is None

    # Unknown ID returns 404 in standard error format
    missing_resp = client.get("/transformers/TX-999")
    assert missing_resp.status_code == 404
    _assert_error_shape(missing_resp.json(), "TRANSFORMER_NOT_FOUND")


def test_rankings_before_and_after_prediction_run(test_context) -> None:
    client, _, _, _ = test_context

    # Before any run: empty list with helpful message and disclaimer
    before_resp = client.get("/predictions/rankings")
    assert before_resp.status_code == 200
    before = before_resp.json()
    assert before["items"] == []
    assert before["total"] == 0
    assert before["run_id"] is None
    assert before["message"]
    assert "Decision support only" in before["disclaimer"]

    # Run predictions for all transformers
    run_resp = client.post("/predictions/run", json={})
    assert run_resp.status_code == 200
    summary = run_resp.json()
    assert summary["count"] == 18
    assert summary["horizon_days"] == 90
    assert summary["model_version"] == "stub-0.1"
    assert summary["is_demo"] is True
    assert "Decision support only" in summary["disclaimer"]

    # Rankings after run
    after_resp = client.get("/predictions/rankings")
    assert after_resp.status_code == 200
    after = after_resp.json()
    assert after["total"] == 18
    assert after["run_id"] == summary["run_id"]
    items = after["items"]
    assert len(items) == 18

    # Verify risk_score range [0, 1], sort order, and sequential ranks
    scores = [item["risk_score"] for item in items]
    assert all(0.0 <= s <= 1.0 for s in scores)
    assert scores == sorted(scores, reverse=True)
    assert [item["rank"] for item in items] == list(range(1, 19))

    # Filter by risk_band and limit
    limited = client.get("/predictions/rankings?risk_band=high&limit=2")
    assert limited.status_code == 200
    limited_items = limited.json()["items"]
    assert len(limited_items) <= 2
    assert all(item["risk_band"] == "high" for item in limited_items)


def test_rankings_tie_break_by_transformer_id(test_context) -> None:
    client, _, _, ranking_service = test_context
    settings = Settings()

    # Store tied scores out of ID order and verify deterministic tie-break
    tied_results = [
        RawPredictionResult(
            transformer_id="TX-010",
            risk_score=0.55,
            top_factors=[],
            recommended_checks=["Verify loading and load trend"],
            model_version="stub-0.1",
            is_demo=True,
        ),
        RawPredictionResult(
            transformer_id="TX-002",
            risk_score=0.55,
            top_factors=[],
            recommended_checks=["Verify loading and load trend"],
            model_version="stub-0.1",
            is_demo=True,
        ),
    ]
    ranking_service.store_run(tied_results, horizon_days=90, settings=settings)

    resp = client.get("/predictions/rankings")
    assert resp.status_code == 200
    ids = [item["transformer_id"] for item in resp.json()["items"]]
    assert ids == ["TX-002", "TX-010"]


def test_get_prediction_by_id_valid_and_invalid(test_context) -> None:
    client, _, _, _ = test_context
    client.post("/predictions/run", json={"transformer_ids": ["TX-001", "TX-002"]})
    rankings = client.get("/predictions/rankings").json()
    assert rankings["total"] == 2
    pred_id = rankings["items"][0]["prediction_id"]

    ok_resp = client.get(f"/predictions/{pred_id}")
    assert ok_resp.status_code == 200
    pred = ok_resp.json()
    assert pred["prediction_id"] == pred_id
    assert "top_factors" in pred
    assert "recommended_checks" in pred
    assert "Decision support only" in pred["disclaimer"]

    missing_resp = client.get("/predictions/non-existent-id")
    assert missing_resp.status_code == 404
    _assert_error_shape(missing_resp.json(), "PREDICTION_NOT_FOUND")


def test_ai_service_failure_returns_503(test_context) -> None:
    client, _, pred_service, _ = test_context
    pred_service.set_should_fail(True)

    resp = client.post("/predictions/run", json={})
    assert resp.status_code == 503
    _assert_error_shape(resp.json(), "AI_SERVICE_UNAVAILABLE")


def test_repository_failure_returns_503(test_context) -> None:
    client, repo, _, _ = test_context
    repo.set_should_fail(True)

    resp = client.get("/transformers")
    assert resp.status_code == 503
    _assert_error_shape(resp.json(), "DATABASE_UNAVAILABLE")


def test_unexpected_500_does_not_leak_stack_trace(test_context) -> None:
    client, repo, _, _ = test_context

    def boom(_transformer_id: str):
        raise RuntimeError("sensitive internal traceback detail")

    repo.get_transformer = boom  # type: ignore[method-assign]
    resp = client.get("/transformers/TX-001")
    assert resp.status_code == 500
    body = resp.json()
    _assert_error_shape(body, "INTERNAL_SERVER_ERROR")
    assert "sensitive internal traceback detail" not in str(body)
