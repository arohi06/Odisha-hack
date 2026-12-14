"""Check a fresh GridGuard production server using only the Python standard library."""
from __future__ import annotations

import argparse
import csv
from io import StringIO
import json
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def check(base: str, update_plan: bool) -> None:
    def request(path, payload=None, expected=200):
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        try:
            response = urlopen(Request(
                base + path, data=body,
                method="PATCH" if body is not None else "GET",
                headers={"Content-Type": "application/json"} if body is not None else {},
            ), timeout=20)
        except HTTPError as error:
            response = error
        with response:
            content = response.read().decode("utf-8-sig")
            if response.status != expected:
                raise AssertionError(f"{path}: expected {expected}, got {response.status}: {content[:200]}")
            return content, response.headers

    def json_response(path, payload=None, expected=200):
        return json.loads(request(path, payload, expected)[0])

    health = json_response("/health")
    assert health["status"] == "ok" and health["source_kind"] == "synthetic"
    overview = json_response("/api/dashboard")
    assert overview["total"] == sum(overview["bands"].values()) > 0
    sample = overview["top_risks"][0]
    asset_id = sample["transformer_id"]
    inventory = json_response("/api/transformers?" + urlencode({
        "region": sample["region"], "search": asset_id, "band": sample["band"], "page_size": 1,
    }))
    assert inventory["total"] == 1 and inventory["items"][0]["transformer_id"] == asset_id
    first = json_response("/api/rankings?page_size=1")
    second = json_response("/api/rankings?page_size=1&page=2")
    assert first["items"][0]["rank"] == 1 and second["items"][0]["rank"] == 2
    detail_url = "/api/transformers/" + asset_id
    detail = json_response(detail_url)
    for name in ("loading", "maintenance"):
        assert json_response(f"{detail_url}/{name}")["items"] == detail[name]
    assert json_response(detail_url + "/explanation")["factors"] == detail["asset"]["factors"]
    analytics = json_response("/api/analytics")
    report = json_response("/api/model-runs")["items"][0]
    assert analytics["bands"] == overview["bands"] and analytics["model"] == report
    assert json_response("/api/settings")["asset_count"] == overview["total"]
    planner = json_response("/api/maintenance-plans?" + urlencode({"search": asset_id, "page_size": 1}))
    assert planner["total"] == 1 and planner["items"][0]["plan_id"] == detail["plan"]["plan_id"]
    for name in ("transformers", "loading", "maintenance", "predictions", "plans"):
        content, headers = request("/api/export/" + name)
        assert headers["Content-Type"].startswith("text/csv") and "attachment" in headers["Content-Disposition"]
        assert {row["source_kind"] for row in csv.DictReader(StringIO(content))} == {"SYNTHETIC_DEMO_DATA"}

    asset_paths = set()
    for route in ("/", "/transformers", "/transformers/" + asset_id, "/rankings", "/planner", "/analytics", "/model", "/settings"):
        content, headers = request(route)
        assert "text/html" in headers["Content-Type"] and 'id="root"' in content
        paths = re.findall(r'(?:src|href)="(/assets/[^"]+)"', content)
        assert paths, f"No built frontend assets referenced by {route}"
        asset_paths.update(paths)
    for path in sorted(asset_paths):
        assert request(path)[0], f"Empty frontend asset: {path}"
    json_response("/api/auth/me", expected=404)
    json_response("/api/recommendations", expected=404)

    if update_plan:
        plan_page = json_response("/api/maintenance-plans?status=Pending&page_size=1")
        assert plan_page["items"], "Fresh demo data must contain a pending plan"
        plan = plan_page["items"][0]
        endpoint = "/api/maintenance-plans/" + plan["plan_id"]
        payload = {"status": "Approved", "expected_status": "Pending", "reviewed_by": "Smoke Test"}
        json_response(endpoint, payload | {"status": "Completed"}, expected=409)
        saved = json_response(endpoint, payload)["item"]
        assert saved["status"] == "Approved"
        json_response(endpoint, payload | {"status": "Deferred"}, expected=409)
        round_trip = json_response("/api/transformers/" + plan["transformer_id"])["plan"]
        assert round_trip["status"] == "Approved" and round_trip["reviewed_by"] == "Smoke Test"
        rows = csv.DictReader(StringIO(request("/api/export/plans")[0]))
        assert next(row for row in rows if row["plan_id"] == plan["plan_id"])["status"] == "Approved"

    print("GridGuard HTTP smoke test passed." + (" Maintenance write verified." if update_plan else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--update-plan", action="store_true", help="Approve one pending plan in a disposable extracted copy")
    args = parser.parse_args()
    check(args.url.rstrip("/"), args.update_plan)
