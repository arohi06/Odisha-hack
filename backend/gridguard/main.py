"""FastAPI application backed only by validated synthetic CSV files."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .csv_repository import CsvRepository, DatasetError
from . import services
from .schemas import PlanUpdate

app = FastAPI(title="GridGuard AI — Synthetic Demo API", version="1.0.0", description="Fictional synthetic data only. No official PS04 results or calibrated failure probabilities.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["GET", "PATCH"], allow_headers=["Content-Type"])
repository = CsvRepository()


DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@app.exception_handler(DatasetError)
def dataset_error_handler(_, exc: DatasetError):
    return JSONResponse(status_code=503, content={"detail": str(exc), "source_kind": "synthetic"})


def _detail(transformer_id: str):
    found = services.detail(repository.load(), transformer_id)
    if found is None:
        raise HTTPException(404, "Synthetic transformer ID not found")
    return found


@app.get("/health")
def health():
    repository.load()
    return {"status": "ok", "source_kind": "synthetic", "database_required": False}


@app.get("/api/dashboard")
def dashboard():
    return services.dashboard(repository.load())


@app.get("/api/transformers")
def transformers(search: str = Query("", max_length=100), band: str | None = Query(None, pattern="^(High|Medium|Low)$"), region: str | None = Query(None, max_length=80), sort: str = Query("risk_desc", pattern="^(risk_desc|risk_asc|id|age_desc)$"), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return services.inventory(repository.load(), search, band, region, sort, page, page_size)


@app.get("/api/transformers/{transformer_id}")
def transformer_detail(transformer_id: str):
    return _detail(transformer_id)


@app.get("/api/transformers/{transformer_id}/loading")
def loading_history(transformer_id: str):
    data = _detail(transformer_id)
    return {"source_kind": "synthetic", "transformer_id": transformer_id, "items": data["loading"]}


@app.get("/api/transformers/{transformer_id}/maintenance")
def maintenance_history(transformer_id: str):
    data = _detail(transformer_id)
    return {"source_kind": "synthetic", "transformer_id": transformer_id, "items": data["maintenance"]}


@app.get("/api/transformers/{transformer_id}/explanation")
def explanation(transformer_id: str):
    data = _detail(transformer_id)
    return {"source_kind": "synthetic", "transformer_id": transformer_id, "score": data["asset"]["score"], "factors": data["asset"]["factors"], "data_quality": data["asset"]["data_quality"], "limitations": data["limitations"]}


@app.get("/api/rankings")
def rankings(search: str = Query("", max_length=100), band: str | None = Query(None, pattern="^(High|Medium|Low)$"), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return services.ranking(repository.load(), search, band, page, page_size)


@app.get("/api/maintenance-plans")
def plans(search: str = Query("", max_length=100), status: str | None = Query(None, pattern="^(Pending|Approved|Scheduled|Completed|Deferred)$"), priority: str | None = Query(None, pattern="^(High|Medium|Low)$"), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return services.plans_list(repository.load(), status, priority, page, page_size, search)


@app.patch("/api/maintenance-plans/{plan_id}")
def update_plan(plan_id: str, payload: PlanUpdate):
    try:
        updated = repository.update_plan(plan_id, payload.status, payload.reviewed_by, payload.expected_status)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    if updated is None:
        raise HTTPException(404, "Synthetic maintenance plan not found")
    return {"source_kind": "synthetic", "item": services.plan_view(updated)}


@app.get("/api/analytics")
def analytics():
    return services.analytics(repository.load())


@app.get("/api/model-runs")
def model_runs():
    report = repository.load().report
    return {"source_kind": "synthetic", "items": [report]}


@app.get("/api/settings")
def settings():
    dataset = repository.load()
    return {"source_kind": "synthetic", "title": "GridGuard AI demo workspace", "data_label": "DEMO / SYNTHETIC DATA", "asset_count": len(dataset.transformers), "regions": sorted({row.region for row in dataset.transformers}), "model_version": dataset.report.get("model_version"), "limitations": dataset.report.get("limitations", []), "authentication": "No login in local CSV demo; engineer name required for plan changes"}


@app.get("/api/export/{dataset_name}")
def export_csv(dataset_name: str):
    names = {"transformers": "transformers.csv", "loading": "loading_records.csv", "maintenance": "maintenance_records.csv", "predictions": "risk_predictions.csv", "plans": "maintenance_plans.csv"}
    if dataset_name not in names:
        raise HTTPException(404, "Export not found")
    filename = names[dataset_name]
    return Response(
        repository.export(filename), media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def frontend_index():
    index = DIST / "index.html"
    if not index.is_file():
        raise HTTPException(404, "Build the frontend or open the Vite development server.")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})


if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")
for page in ("/", "/transformers", "/rankings", "/planner", "/analytics", "/model", "/settings"):
    app.add_api_route(page, frontend_index, methods=["GET"], include_in_schema=False)


@app.get("/transformers/{transformer_id}", include_in_schema=False)
def frontend_detail(transformer_id: str):
    return frontend_index()
