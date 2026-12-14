"""Validated, local synthetic CSV storage. No database or credentials required."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
import json
import os
from pathlib import Path
from threading import RLock
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from .schemas import ModelReport

LABEL = "SYNTHETIC_DEMO_DATA"
TRANSITIONS = {
    "Pending": ("Approved", "Deferred"),
    "Approved": ("Scheduled", "Deferred"),
    "Scheduled": ("Completed", "Deferred"),
    "Deferred": ("Pending",),
    "Completed": (),
}
FILES = ("transformers.csv", "loading_records.csv", "maintenance_records.csv", "risk_predictions.csv", "maintenance_plans.csv")


class DatasetError(Exception):
    pass


class DemoRow(BaseModel):
    source_kind: Literal["SYNTHETIC_DEMO_DATA"]


class TransformerRow(DemoRow):
    transformer_id: str = Field(pattern=r"^DEMO-TX-\d{4}$")
    name: str = Field(min_length=1)
    region: str = Field(min_length=1)
    installation_year: int = Field(ge=1950, le=2026)
    capacity_kva: int = Field(gt=0)
    condition: Literal["Good", "Fair", "Poor"]
    synthetic_fault_label: int = Field(ge=0, le=1)


class LoadingRow(DemoRow):
    record_id: str = Field(pattern=r"^DEMO-LOAD-")
    transformer_id: str
    observed_on: date
    loading_pct: float = Field(ge=0, le=200)
    peak_loading_pct: float = Field(ge=0, le=200)


class MaintenanceRow(DemoRow):
    record_id: str = Field(pattern=r"^DEMO-MAINT-")
    transformer_id: str
    occurred_on: date
    category: Literal["Preventive", "Corrective", "Fault"]
    observation: str = Field(min_length=1)
    status: Literal["Open", "Closed"]


class PredictionRow(DemoRow):
    transformer_id: str
    risk_score: float = Field(ge=0, le=1)
    risk_category: Literal["High", "Medium", "Low"]
    rank: int = Field(ge=1)
    factors_json: str
    data_quality: Literal["Available", "Limited"]


class PlanRow(DemoRow):
    plan_id: str = Field(pattern=r"^DEMO-PLAN-")
    transformer_id: str
    priority: Literal["High", "Medium", "Low"]
    action: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    suggested_timeframe: str = Field(min_length=1)
    status: Literal["Pending", "Approved", "Scheduled", "Completed", "Deferred"]
    reviewed_by: str
    updated_at: date


@dataclass
class DemoDataset:
    transformers: list[TransformerRow]
    loading: list[LoadingRow]
    maintenance: list[MaintenanceRow]
    predictions: list[PredictionRow]
    plans: list[PlanRow]
    report: dict


class CsvRepository:
    def __init__(self, data_dir: Path | None = None):
        self.data_dir = data_dir or Path(__file__).resolve().parents[2] / "demo_data"
        self._lock = RLock()

    def _read(self, filename: str, model: type[BaseModel]) -> list:
        path = self.data_dir / filename
        if not path.is_file():
            raise DatasetError(f"Missing synthetic demo file: {filename}. Run the generator first.")
        try:
            with path.open("r", newline="", encoding="utf-8-sig") as handle:
                reader = csv.DictReader(handle)
                if reader.fieldnames is None or len(reader.fieldnames) != len(set(reader.fieldnames)):
                    raise DatasetError(f"Invalid CSV header in {filename}")
                if set(reader.fieldnames) != set(model.model_fields):
                    raise DatasetError(f"Unexpected columns in {filename}")
                rows = []
                for row in reader:
                    if None in row or None in row.values():
                        raise DatasetError(f"Incorrect number of columns in {filename}")
                    rows.append(model.model_validate(row))
        except (OSError, UnicodeError, csv.Error, ValidationError) as exc:
            raise DatasetError(f"Malformed synthetic demo file: {filename}") from exc
        if not rows:
            raise DatasetError(f"Empty synthetic demo file: {filename}")
        return rows

    @staticmethod
    def _unique(rows: list, key: str, filename: str) -> None:
        values = [getattr(row, key) for row in rows]
        if len(values) != len(set(values)):
            raise DatasetError(f"Duplicate {key} in {filename}")

    def load(self) -> DemoDataset:
        with self._lock:
            transformers = self._read("transformers.csv", TransformerRow)
            loading = self._read("loading_records.csv", LoadingRow)
            maintenance = self._read("maintenance_records.csv", MaintenanceRow)
            predictions = self._read("risk_predictions.csv", PredictionRow)
            plans = self._read("maintenance_plans.csv", PlanRow)
            for rows, key, name in ((transformers, "transformer_id", FILES[0]), (loading, "record_id", FILES[1]), (maintenance, "record_id", FILES[2]), (predictions, "transformer_id", FILES[3]), (plans, "plan_id", FILES[4])):
                self._unique(rows, key, name)
            self._unique(plans, "transformer_id", FILES[4])
            ids = {row.transformer_id for row in transformers}
            if {row.transformer_id for row in predictions} != ids or {row.transformer_id for row in plans} != ids:
                raise DatasetError("Prediction or plan IDs do not match transformer IDs")
            if any(row.transformer_id not in ids for row in loading + maintenance):
                raise DatasetError("History contains an unknown transformer ID")
            if {row.rank for row in predictions} != set(range(1, len(ids) + 1)):
                raise DatasetError("Prediction ranks must be unique and contiguous")
            by_prediction = {row.transformer_id: row for row in predictions}
            if any(plan.priority != by_prediction[plan.transformer_id].risk_category for plan in plans):
                raise DatasetError("Plan priority disagrees with prediction")
            for row in predictions:
                try:
                    factors = json.loads(row.factors_json)
                    if not isinstance(factors, list) or not all(isinstance(x, str) for x in factors):
                        raise ValueError("Invalid factors")
                except (ValueError, TypeError) as exc:
                    raise DatasetError("Malformed explanation data") from exc
            try:
                report = json.loads((self.data_dir / "model_report.json").read_text(encoding="utf-8"))
                report = ModelReport.model_validate(report).model_dump(mode="json")
                if report["selected"] not in report["comparison"]:
                    raise ValueError("Selected model is missing validation metrics")
            except (OSError, UnicodeError, ValueError) as exc:
                raise DatasetError("Missing or malformed synthetic model report") from exc
            return DemoDataset(transformers, loading, maintenance, predictions, plans, report)

    def export(self, filename: str) -> bytes:
        with self._lock:
            self.load()
            try:
                return (self.data_dir / filename).read_bytes()
            except OSError as exc:
                raise DatasetError(f"Could not read synthetic demo file: {filename}") from exc

    def update_plan(
        self, plan_id: str, status: str, reviewed_by: str, expected_status: str | None = None,
    ) -> PlanRow | None:
        with self._lock:
            dataset = self.load()
            plan = next((row for row in dataset.plans if row.plan_id == plan_id), None)
            if plan is None:
                return None
            if expected_status is not None and plan.status != expected_status:
                raise ValueError(f"Plan is now {plan.status}. Reload the plan before updating it.")
            if status not in TRANSITIONS[plan.status]:
                raise ValueError(f"Invalid transition from {plan.status} to {status}")
            plan.status = status
            plan.reviewed_by = reviewed_by
            plan.updated_at = date.today()
            path = self.data_dir / "maintenance_plans.csv"
            temporary = self.data_dir / "maintenance_plans.csv.tmp"
            try:
                with temporary.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=list(PlanRow.model_fields))
                    writer.writeheader()
                    for item in dataset.plans:
                        writer.writerow(item.model_dump(mode="json"))
                os.replace(temporary, path)
            except OSError as exc:
                raise DatasetError("Could not save synthetic maintenance plans") from exc
            finally:
                if temporary.exists():
                    try:
                        temporary.unlink()
                    except OSError:
                        pass
            return plan
