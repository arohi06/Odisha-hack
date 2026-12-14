"""Pydantic schemas for distribution transformers and their history records."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from backend.schemas.common import PaginatedResponse, RiskBand

TransformerSortBy = Literal[
    "transformer_id",
    "capacity_kva",
    "age_years",
    "load_pct",
    "maintenance_count",
    "last_maintenance_date",
]
SortOrder = Literal["asc", "desc"]


class Transformer(BaseModel):
    """Core distribution transformer record (no consumer-identifying data)."""

    transformer_id: str = Field(..., examples=["TX-001"])
    location: str = Field(
        ...,
        description="Masked area or feeder code (never a consumer address).",
        examples=["AREA-NORTH-04"],
    )
    capacity_kva: float = Field(..., gt=0, examples=[250.0])
    age_years: float | None = Field(default=None, ge=0, examples=[14.5])
    load_pct: float | None = Field(
        default=None,
        ge=0,
        description="Recent peak or average load percentage relative to rated kVA.",
        examples=[82.4],
    )
    maintenance_count: int = Field(..., ge=0, examples=[3])
    last_maintenance_date: date | None = Field(default=None, examples=["2025-08-19"])
    work_notes: str | None = Field(
        default=None,
        examples=["Routine bushing inspection completed; minor oil weep noted."],
    )
    failure_history: str | None = Field(
        default=None,
        examples=["None recorded"],
    )
    # Populated once a prediction run exists so the frontend can display/filter bands
    risk_band: RiskBand | None = Field(default=None, examples=["medium"])
    is_demo: bool = Field(
        default=True,
        description="True when served from synthetic stub data rather than live DB records.",
    )


class LoadingHistoryPoint(BaseModel):
    """Single historical loading measurement for a transformer."""

    recorded_at: datetime = Field(..., examples=["2026-11-15T12:00:00Z"])
    load_pct: float = Field(..., ge=0, examples=[84.2])
    kva: float | None = Field(default=None, ge=0, examples=[210.5])


class MaintenanceHistoryEntry(BaseModel):
    """Single historical maintenance log entry for a transformer."""

    performed_at: date = Field(..., examples=["2025-08-19"])
    work_type: str = Field(..., examples=["Preventive Inspection"])
    notes: str | None = Field(
        default=None,
        examples=["Checked oil level and tightened LV terminals."],
    )


class TransformerDetail(Transformer):
    """Detailed transformer view including available loading and maintenance history."""

    loading_history: list[LoadingHistoryPoint] = Field(default_factory=list)
    maintenance_history: list[MaintenanceHistoryEntry] = Field(default_factory=list)


class TransformerListResponse(PaginatedResponse[Transformer]):
    """Paginated response for GET /transformers."""

    is_demo: bool = Field(
        default=True,
        description="True when served from synthetic stub data.",
    )
