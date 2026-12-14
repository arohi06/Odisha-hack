import shutil
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from gridguard import main
from gridguard.csv_repository import CsvRepository

SRC = Path(__file__).resolve().parents[2] / "demo_data"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    shutil.copytree(SRC, tmp_path / "d")
    monkeypatch.setattr(main, "repository", CsvRepository(tmp_path / "d"))
    return TestClient(main.app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["database_required"] is False


def test_dashboard_counts(client):
    d = client.get("/api/dashboard").json()
    assert d["total"] == 150 and sum(d["bands"].values()) == 150


def test_inventory_filter_search_pagination(client):
    r = client.get("/api/transformers", params={"band": "High", "page_size": 5}).json()
    assert r["total"] == 30 and len(r["items"]) == 5
    assert all(i["band"] == "High" for i in r["items"])
    assert client.get("/api/transformers", params={"search": "0011"}).json()["total"] == 1
    assert client.get("/api/transformers", params={"page_size": 1000}).status_code == 422


def test_rankings_sorted(client):
    ranks = [i["rank"] for i in client.get("/api/rankings").json()["items"]]
    assert ranks == sorted(ranks) and ranks[0] == 1


def test_detail_and_history(client):
    d = client.get("/api/transformers/DEMO-TX-0011").json()
    assert d["asset"]["rank"] >= 1 and d["plan"]["status"] == "Pending"
    assert client.get("/api/transformers/DEMO-TX-0011/loading").json()["items"]
    assert "items" in client.get("/api/transformers/DEMO-TX-0011/maintenance").json()
    assert client.get("/api/transformers/DEMO-TX-0011/explanation").json()["factors"]
    assert client.get("/api/transformers/NOPE").status_code == 404


def test_plan_transitions_persist(client):
    pid = client.get("/api/maintenance-plans").json()["items"][0]["plan_id"]
    bad = client.patch(f"/api/maintenance-plans/{pid}", json={"status": "Completed", "reviewed_by": "A Engineer"})
    assert bad.status_code == 409
    ok = client.patch(f"/api/maintenance-plans/{pid}", json={"status": "Approved", "reviewed_by": "A Engineer"})
    assert ok.status_code == 200
    items = client.get("/api/maintenance-plans", params={"status": "Approved"}).json()["items"]
    assert items[0]["reviewed_by"] == "A Engineer"
    assert client.patch("/api/maintenance-plans/NOPE", json={"status": "Approved", "reviewed_by": "A Engineer"}).status_code == 404
    assert client.patch(f"/api/maintenance-plans/{pid}", json={"status": "Bogus", "reviewed_by": "A Engineer"}).status_code == 422


def test_plan_search_and_stale_status(client):
    result = client.get("/api/maintenance-plans", params={"search": "  demo transformer 0011  "}).json()
    assert result["total"] == 1
    plan = result["items"][0]
    assert plan["allowed_statuses"] == ["Approved", "Deferred"]
    path = f"/api/maintenance-plans/{plan['plan_id']}"
    update = {"status": "Approved", "expected_status": "Pending", "reviewed_by": "  Ásha Rao  "}
    saved = client.patch(path, json=update)
    assert saved.status_code == 200
    assert saved.json()["item"]["reviewed_by"] == "Ásha Rao"
    assert saved.json()["item"]["allowed_statuses"] == ["Scheduled", "Deferred"]
    assert client.patch(path, json=update | {"status": "Deferred"}).status_code == 409
    export = client.get("/api/export/plans")
    assert "attachment" in export.headers["content-disposition"]
    assert "Ásha Rao" in export.text


def test_legacy_endpoints_are_absent(client):
    for route in ("/api/auth/me", "/api/candidates", "/api/recommendations"):
        assert client.get(route).status_code == 404


def test_analytics_model_settings_export(client):
    assert client.get("/api/analytics").json()["loading_trend"]
    assert client.get("/api/model-runs").json()["items"][0]["selected"]
    assert client.get("/api/settings").json()["asset_count"] == 150
    r = client.get("/api/export/transformers")
    assert r.status_code == 200 and r.text.startswith("transformer_id")
    assert client.get("/api/export/secret").status_code == 404


def test_missing_and_malformed_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "repository", CsvRepository(tmp_path))
    c = TestClient(main.app)
    assert c.get("/api/dashboard").status_code == 503
    shutil.copytree(SRC, tmp_path / "bad")
    (tmp_path / "bad" / "transformers.csv").write_text("transformer_id,name\nX,Y\n")
    monkeypatch.setattr(main, "repository", CsvRepository(tmp_path / "bad"))
    assert c.get("/health").status_code == 503
