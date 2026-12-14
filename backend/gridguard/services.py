"""Pure read models for the synthetic CSV API."""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from .csv_repository import DemoDataset, TRANSITIONS


def prediction_view(row) -> dict:
    return {"transformer_id": row.transformer_id, "score": row.risk_score, "band": row.risk_category, "rank": row.rank, "factors": json.loads(row.factors_json), "data_quality": row.data_quality, "source_kind": "synthetic"}


def plan_view(row) -> dict:
    return {**row.model_dump(mode="json"), "source_kind": "synthetic", "allowed_statuses": TRANSITIONS[row.status]}


def asset_view(asset, prediction) -> dict:
    return {"transformer_id": asset.transformer_id, "name": asset.name, "region": asset.region, "installation_year": asset.installation_year, "capacity_kva": asset.capacity_kva, "condition": asset.condition, **prediction_view(prediction)}


def bundle(dataset: DemoDataset) -> dict:
    assets = {row.transformer_id: row for row in dataset.transformers}
    predictions = {row.transformer_id: row for row in dataset.predictions}
    plans = {row.transformer_id: row for row in dataset.plans}
    loading = defaultdict(list)
    maintenance = defaultdict(list)
    for row in dataset.loading:
        loading[row.transformer_id].append(row.model_dump(mode="json"))
    for row in dataset.maintenance:
        maintenance[row.transformer_id].append(row.model_dump(mode="json"))
    for records in loading.values():
        records.sort(key=lambda row: row["observed_on"])
    for records in maintenance.values():
        records.sort(key=lambda row: row["occurred_on"], reverse=True)
    return {"assets": assets, "predictions": predictions, "plans": plans, "loading": loading, "maintenance": maintenance}


def inventory(dataset: DemoDataset, search: str = "", band: str | None = None, region: str | None = None, sort: str = "risk_desc", page: int = 1, page_size: int = 20) -> dict:
    predictions = {row.transformer_id: row for row in dataset.predictions}
    items = [asset_view(asset, predictions[asset.transformer_id]) for asset in dataset.transformers]
    if search.strip():
        needle = search.strip().casefold()
        items = [item for item in items if needle in item["transformer_id"].casefold() or needle in item["name"].casefold()]
    if band:
        items = [item for item in items if item["band"] == band]
    if region:
        items = [item for item in items if item["region"] == region]
    sorters = {"risk_desc": lambda item: (item["rank"], item["transformer_id"]), "risk_asc": lambda item: (-item["rank"], item["transformer_id"]), "id": lambda item: item["transformer_id"], "age_desc": lambda item: (item["installation_year"], item["transformer_id"])}
    items.sort(key=sorters[sort])
    return {"source_kind": "synthetic", "total": len(items), "page": page, "page_size": page_size, "items": items[(page - 1) * page_size: page * page_size]}


def ranking(dataset: DemoDataset, search: str = "", band: str | None = None, page: int = 1, page_size: int = 20) -> dict:
    return inventory(dataset, search=search, band=band, sort="risk_desc", page=page, page_size=page_size)


def detail(dataset: DemoDataset, transformer_id: str) -> dict | None:
    joined = bundle(dataset)
    asset = joined["assets"].get(transformer_id)
    if asset is None:
        return None
    return {"source_kind": "synthetic", "asset": asset_view(asset, joined["predictions"][transformer_id]), "loading": joined["loading"][transformer_id], "maintenance": joined["maintenance"][transformer_id], "plan": plan_view(joined["plans"][transformer_id]), "limitations": ["All data is fictional synthetic demo data", "Ranking scores are not calibrated failure probabilities"]}


def plans_list(dataset: DemoDataset, status: str | None = None, priority: str | None = None, page: int = 1, page_size: int = 20, search: str = "") -> dict:
    predictions = {row.transformer_id: row for row in dataset.predictions}
    names = {asset.transformer_id: asset.name for asset in dataset.transformers}
    items = [{**plan_view(plan), "rank": predictions[plan.transformer_id].rank, "score": predictions[plan.transformer_id].risk_score} for plan in dataset.plans]
    if needle := search.strip().casefold():
        items = [item for item in items if needle in item["transformer_id"].casefold() or needle in names[item["transformer_id"]].casefold()]
    if status:
        items = [item for item in items if item["status"] == status]
    if priority:
        items = [item for item in items if item["priority"] == priority]
    items.sort(key=lambda item: item["rank"])
    return {"source_kind": "synthetic", "total": len(items), "page": page, "page_size": page_size, "items": items[(page - 1) * page_size: page * page_size]}


def dashboard(dataset: DemoDataset) -> dict:
    joined = bundle(dataset)
    bands = Counter(row.risk_category for row in dataset.predictions)
    statuses = Counter(row.status for row in dataset.plans)
    latest_loading = []
    for transformer_id in joined["assets"]:
        records = joined["loading"][transformer_id]
        if records:
            latest_loading.append(records[-1]["loading_pct"])
    top = sorted(dataset.predictions, key=lambda row: row.rank)[:5]
    return {"source_kind": "synthetic", "label": "DEMO / SYNTHETIC DATA", "total": len(dataset.transformers), "bands": {name: bands[name] for name in ("High", "Medium", "Low")}, "pending": statuses["Pending"], "plan_statuses": dict(statuses), "maintenance_records": len(dataset.maintenance), "average_latest_loading_pct": round(sum(latest_loading) / len(latest_loading), 1) if latest_loading else None, "top_risks": [asset_view(joined["assets"][row.transformer_id], row) for row in top], "run": {"version": dataset.report.get("model_version"), "as_of": dataset.report.get("as_of"), "source_kind": "synthetic"}}


def analytics(dataset: DemoDataset) -> dict:
    loading_by_month = defaultdict(list)
    maintenance_by_month = Counter()
    for row in dataset.loading:
        loading_by_month[row.observed_on.strftime("%Y-%m")].append(row.loading_pct)
    for row in dataset.maintenance:
        maintenance_by_month[row.occurred_on.strftime("%Y-%m")] += 1
    return {"source_kind": "synthetic", "label": "SYNTHETIC DEMO METRICS — NOT PS04 PERFORMANCE", "bands": dashboard(dataset)["bands"], "categories": [{"name": name, "count": count} for name, count in sorted(Counter(row.category for row in dataset.maintenance).items())], "regions": [{"name": name, "count": count} for name, count in sorted(Counter(row.region for row in dataset.transformers).items())], "loading_trend": [{"month": month, "average_pct": round(sum(values) / len(values), 1)} for month, values in sorted(loading_by_month.items())], "maintenance_trend": [{"month": month, "count": count} for month, count in sorted(maintenance_by_month.items())], "model": dataset.report}
