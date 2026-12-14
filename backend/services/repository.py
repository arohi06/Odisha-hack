"""Repository interface (Protocol) and in-memory synthetic stub implementation."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Protocol, runtime_checkable

from fastapi import Depends

from backend.core.config import Settings, get_settings
from backend.core.errors import ServiceUnavailableError
from backend.schemas.common import RiskBand
from backend.schemas.transformer import (
    LoadingHistoryPoint,
    MaintenanceHistoryEntry,
    SortOrder,
    Transformer,
    TransformerSortBy,
)


@dataclass(frozen=True)
class TransformerFilters:
    """Query filters and sorting options for listing transformers."""

    risk_band: RiskBand | None = None
    location: str | None = None
    search: str | None = None
    sort_by: TransformerSortBy = "transformer_id"
    sort_order: SortOrder = "asc"
    # Populated by the API from the latest prediction run so DB doesn't own AI state
    risk_bands_by_id: dict[str, RiskBand] | None = None


@runtime_checkable
class TransformerRepository(Protocol):
    """Contract for database access functions to be provided by Nidhi (SQLite MVP)."""

    def list_transformers(
        self,
        filters: TransformerFilters,
        page: int,
        page_size: int,
    ) -> tuple[list[Transformer], int]:
        """Return a paginated slice of transformers and the total matching count."""
        ...

    def get_transformer(self, transformer_id: str) -> Transformer | None:
        """Return a single transformer by ID, or None if it does not exist."""
        ...

    def get_loading_history(self, transformer_id: str) -> list[LoadingHistoryPoint]:
        """Return available loading history points for a transformer."""
        ...

    def get_maintenance_history(
        self, transformer_id: str
    ) -> list[MaintenanceHistoryEntry]:
        """Return available maintenance log entries for a transformer."""
        ...


def _build_synthetic_transformers() -> list[Transformer]:
    """Generate 18 synthetic, non-identifying distribution transformer records."""
    # All locations are masked area/feeder codes; no consumer names, addresses, or meters.
    raw_records: list[dict] = [
        {
            "transformer_id": "TX-001",
            "location": "AREA-NORTH-01",
            "capacity_kva": 250.0,
            "age_years": 18.5,
            "load_pct": 94.2,
            "maintenance_count": 2,
            "last_maintenance_date": date(2024, 5, 14),
            "work_notes": "Minor oil weep noted on HV bushing during last check.",
            "failure_history": "2023-11: LV fuse blown during peak evening load",
        },
        {
            "transformer_id": "TX-002",
            "location": "AREA-NORTH-02",
            "capacity_kva": 160.0,
            "age_years": 9.0,
            "load_pct": 61.5,
            "maintenance_count": 4,
            "last_maintenance_date": date(2026, 7, 10),
            "work_notes": "Silica gel breather replaced.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-003",
            "location": "AREA-EAST-01",
            "capacity_kva": 400.0,
            "age_years": 22.0,
            "load_pct": 88.7,
            "maintenance_count": 1,
            "last_maintenance_date": date(2023, 9, 2),
            "work_notes": "Overdue for dissolved gas / oil dielectric check.",
            "failure_history": "2022-06: Tap changer contact overheating",
        },
        {
            "transformer_id": "TX-004",
            "location": "AREA-EAST-02",
            "capacity_kva": 100.0,
            "age_years": 5.5,
            "load_pct": 45.0,
            "maintenance_count": 3,
            "last_maintenance_date": date(2026, 9, 21),
            "work_notes": "Routine inspection normal.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-005",
            "location": "AREA-SOUTH-01",
            "capacity_kva": 250.0,
            "age_years": 15.0,
            "load_pct": 79.4,
            "maintenance_count": 3,
            "last_maintenance_date": date(2025, 11, 8),
            "work_notes": "Thermography showed slightly warm LV terminal.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-006",
            "location": "AREA-SOUTH-02",
            "capacity_kva": 63.0,
            "age_years": 12.0,
            "load_pct": 52.3,
            "maintenance_count": 2,
            "last_maintenance_date": date(2026, 3, 18),
            "work_notes": None,
            "failure_history": None,
        },
        {
            "transformer_id": "TX-007",
            "location": "AREA-WEST-01",
            "capacity_kva": 630.0,
            "age_years": 20.0,
            "load_pct": 91.0,
            "maintenance_count": 5,
            "last_maintenance_date": date(2025, 2, 12),
            "work_notes": "High commercial feeder load; radiator fins cleaned.",
            "failure_history": "2024-05: Buchholz relay alarm",
        },
        {
            "transformer_id": "TX-008",
            "location": "AREA-WEST-02",
            "capacity_kva": 160.0,
            "age_years": None,  # Intentionally nullable to verify null-safety
            "load_pct": 68.0,
            "maintenance_count": 1,
            "last_maintenance_date": None,
            "work_notes": "Nameplate age illegible; baseline inspection pending.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-009",
            "location": "AREA-CENTRAL-01",
            "capacity_kva": 250.0,
            "age_years": 7.0,
            "load_pct": 38.5,
            "maintenance_count": 4,
            "last_maintenance_date": date(2026, 10, 5),
            "work_notes": "All readings within normal band.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-010",
            "location": "AREA-CENTRAL-02",
            "capacity_kva": 400.0,
            "age_years": 16.0,
            "load_pct": 83.6,
            "maintenance_count": 2,
            "last_maintenance_date": date(2024, 12, 19),
            "work_notes": "Oil level near lower sight-glass mark.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-011",
            "location": "AREA-NORTH-03",
            "capacity_kva": 100.0,
            "age_years": 11.5,
            "load_pct": None,  # Intentionally nullable to verify null-safety
            "maintenance_count": 2,
            "last_maintenance_date": date(2026, 1, 25),
            "work_notes": "Load logger offline during last cycle.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-012",
            "location": "AREA-EAST-03",
            "capacity_kva": 250.0,
            "age_years": 19.0,
            "load_pct": 86.5,
            "maintenance_count": 2,
            "last_maintenance_date": date(2024, 8, 30),
            "work_notes": "Corrosion observed on conservator bracket.",
            "failure_history": "2021-08: Bushing flashover",
        },
        {
            "transformer_id": "TX-013",
            "location": "AREA-SOUTH-03",
            "capacity_kva": 160.0,
            "age_years": 4.0,
            "load_pct": 42.1,
            "maintenance_count": 2,
            "last_maintenance_date": date(2026, 8, 14),
            "work_notes": "Installed in 2022; clean condition.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-014",
            "location": "AREA-WEST-03",
            "capacity_kva": 250.0,
            "age_years": 13.5,
            "load_pct": 74.0,
            "maintenance_count": 3,
            "last_maintenance_date": date(2025, 6, 3),
            "work_notes": "Neutral earthing resistance checked.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-015",
            "location": "AREA-CENTRAL-03",
            "capacity_kva": 63.0,
            "age_years": 24.0,
            "load_pct": 77.5,
            "maintenance_count": 1,
            "last_maintenance_date": date(2023, 4, 11),
            "work_notes": "Aging unit scheduled for condition assessment.",
            "failure_history": "2023-03: Oil top-up after gasket leak",
        },
        {
            "transformer_id": "TX-016",
            "location": "AREA-NORTH-04",
            "capacity_kva": 400.0,
            "age_years": 8.0,
            "load_pct": 58.9,
            "maintenance_count": 3,
            "last_maintenance_date": date(2026, 5, 29),
            "work_notes": "Routine check completed.",
            "failure_history": "None recorded",
        },
        {
            "transformer_id": "TX-017",
            "location": "AREA-EAST-04",
            "capacity_kva": 160.0,
            "age_years": 17.0,
            "load_pct": 90.4,
            "maintenance_count": 2,
            "last_maintenance_date": date(2024, 10, 7),
            "work_notes": "Peak summer/winter evening load spikes noted.",
            "failure_history": "2024-01: Feeder breaker trip",
        },
        {
            "transformer_id": "TX-018",
            "location": "AREA-SOUTH-04",
            "capacity_kva": 100.0,
            "age_years": 6.5,
            "load_pct": 49.0,
            "maintenance_count": 0,
            "last_maintenance_date": None,
            "work_notes": None,
            "failure_history": None,
        },
    ]
    return [Transformer(**rec, is_demo=True) for rec in raw_records]


class InMemoryStubRepository:
    """In-memory synthetic repository used until Nidhi's SQLite module is wired in."""

    def __init__(self) -> None:
        self._transformers: list[Transformer] = _build_synthetic_transformers()
        self._by_id: dict[str, Transformer] = {
            t.transformer_id: t for t in self._transformers
        }
        self._should_fail: bool = False

    def set_should_fail(self, should_fail: bool) -> None:
        """Test helper to simulate a database outage (503)."""
        self._should_fail = should_fail

    def _check_available(self) -> None:
        if self._should_fail:
            raise ServiceUnavailableError(
                "Database repository is temporarily unavailable.",
                code="DATABASE_UNAVAILABLE",
            )

    def list_transformers(
        self,
        filters: TransformerFilters,
        page: int,
        page_size: int,
    ) -> tuple[list[Transformer], int]:
        self._check_available()
        risk_map = filters.risk_bands_by_id or {}

        # Attach latest known risk_band (if any) before filtering and sorting
        items: list[Transformer] = [
            t.model_copy(update={"risk_band": risk_map.get(t.transformer_id)})
            for t in self._transformers
        ]

        if filters.risk_band is not None:
            items = [t for t in items if t.risk_band == filters.risk_band]

        if filters.location:
            loc_query = filters.location.strip().lower()
            items = [t for t in items if loc_query in t.location.lower()]

        if filters.search:
            q = filters.search.strip().lower()
            items = [
                t
                for t in items
                if q in t.transformer_id.lower() or q in t.location.lower()
            ]

        reverse = filters.sort_order == "desc"

        def sort_key(t: Transformer) -> tuple[bool, object]:
            val = getattr(t, filters.sort_by)
            # Always place None values last regardless of asc/desc
            return (val is None, val if val is not None else "")

        if reverse:
            # Sort non-nulls descending, keep nulls at the end
            non_null = sorted(
                [t for t in items if getattr(t, filters.sort_by) is not None],
                key=lambda t: getattr(t, filters.sort_by),
                reverse=True,
            )
            nulls = [t for t in items if getattr(t, filters.sort_by) is None]
            items = non_null + nulls
        else:
            items = sorted(items, key=sort_key)

        total = len(items)
        start = (page - 1) * page_size
        end = start + page_size
        return items[start:end], total

    def get_transformer(self, transformer_id: str) -> Transformer | None:
        self._check_available()
        return self._by_id.get(transformer_id)

    def get_loading_history(self, transformer_id: str) -> list[LoadingHistoryPoint]:
        self._check_available()
        transformer = self._by_id.get(transformer_id)
        if transformer is None or transformer.load_pct is None:
            return []

        base_load = transformer.load_pct
        cap = transformer.capacity_kva
        # Return 3 synthetic historical points for demo visualization
        return [
            LoadingHistoryPoint(
                recorded_at=datetime(2026, 9, 15, 18, 0, tzinfo=timezone.utc),
                load_pct=round(max(0.0, base_load - 4.5), 1),
                kva=round(cap * max(0.0, base_load - 4.5) / 100.0, 1),
            ),
            LoadingHistoryPoint(
                recorded_at=datetime(2026, 10, 15, 18, 0, tzinfo=timezone.utc),
                load_pct=round(max(0.0, base_load - 1.8), 1),
                kva=round(cap * max(0.0, base_load - 1.8) / 100.0, 1),
            ),
            LoadingHistoryPoint(
                recorded_at=datetime(2026, 11, 15, 18, 0, tzinfo=timezone.utc),
                load_pct=round(base_load, 1),
                kva=round(cap * base_load / 100.0, 1),
            ),
        ]

    def get_maintenance_history(
        self, transformer_id: str
    ) -> list[MaintenanceHistoryEntry]:
        self._check_available()
        transformer = self._by_id.get(transformer_id)
        if transformer is None or transformer.last_maintenance_date is None:
            return []

        return [
            MaintenanceHistoryEntry(
                performed_at=transformer.last_maintenance_date,
                work_type="Preventive Inspection",
                notes=transformer.work_notes or "Routine visual and oil level check.",
            )
        ]


_stub_repository = InMemoryStubRepository()


def get_repository(
    settings: Settings = Depends(get_settings),
) -> TransformerRepository:
    """FastAPI dependency returning the active TransformerRepository implementation."""
    if settings.use_stub_repository:
        return _stub_repository

    # TODO(Nidhi): Replace this block with Nidhi's SQLite repository implementation, e.g.:
    #   from db.repository import SQLiteTransformerRepository
    #   return SQLiteTransformerRepository(settings.database_url)
    raise ServiceUnavailableError(
        "Real database repository is not wired yet. Set USE_STUB_REPOSITORY=true.",
        code="DATABASE_UNAVAILABLE",
    )
