"""Endpoints for listing and inspecting distribution transformers."""

from fastapi import APIRouter, Depends, Query, status

from backend.core.config import Settings, get_settings
from backend.core.errors import TransformerNotFoundError
from backend.schemas.common import ErrorResponse, RiskBand
from backend.schemas.transformer import (
    SortOrder,
    TransformerDetail,
    TransformerListResponse,
    TransformerSortBy,
)
from backend.services.ranking_service import RankingService, get_ranking_service
from backend.services.repository import (
    TransformerFilters,
    TransformerRepository,
    get_repository,
)

router = APIRouter(prefix="/transformers", tags=["transformers"])


@router.get(
    "",
    response_model=TransformerListResponse,
    status_code=status.HTTP_200_OK,
    summary="List distribution transformers",
    responses={
        422: {"model": ErrorResponse, "description": "Invalid query parameter."},
        503: {"model": ErrorResponse, "description": "Database repository unavailable."},
    },
)
def list_transformers(
    page: int = Query(default=1, ge=1, description="1-based page number."),
    page_size: int = Query(
        default=20, ge=1, le=100, description="Items per page (max 100)."
    ),
    risk_band: RiskBand | None = Query(
        default=None, description="Filter by latest assigned risk band."
    ),
    location: str | None = Query(
        default=None, description="Filter by masked area/feeder code."
    ),
    search: str | None = Query(
        default=None, description="Search by transformer ID or location text."
    ),
    sort_by: TransformerSortBy = Query(
        default="transformer_id", description="Field to sort by."
    ),
    sort_order: SortOrder = Query(default="asc", description="Sort direction."),
    repo: TransformerRepository = Depends(get_repository),
    ranking_service: RankingService = Depends(get_ranking_service),
    settings: Settings = Depends(get_settings),
) -> TransformerListResponse:
    """Return a paginated, filtered, and sorted list of transformers."""
    filters = TransformerFilters(
        risk_band=risk_band,
        location=location,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        risk_bands_by_id=ranking_service.get_latest_risk_bands(),
    )
    items, total = repo.list_transformers(filters, page=page, page_size=page_size)
    return TransformerListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        is_demo=settings.use_stub_repository,
    )


@router.get(
    "/{transformer_id}",
    response_model=TransformerDetail,
    status_code=status.HTTP_200_OK,
    summary="Get transformer details and history",
    responses={
        404: {"model": ErrorResponse, "description": "Transformer ID not found."},
        503: {"model": ErrorResponse, "description": "Database repository unavailable."},
    },
)
def get_transformer_detail(
    transformer_id: str,
    repo: TransformerRepository = Depends(get_repository),
    ranking_service: RankingService = Depends(get_ranking_service),
) -> TransformerDetail:
    """Return transformer attributes plus available loading and maintenance history."""
    transformer = repo.get_transformer(transformer_id)
    if transformer is None:
        raise TransformerNotFoundError(transformer_id)

    loading_history = repo.get_loading_history(transformer_id)
    maintenance_history = repo.get_maintenance_history(transformer_id)
    latest_band = ranking_service.get_latest_risk_bands().get(transformer_id)

    return TransformerDetail(
        **transformer.model_dump(exclude={"risk_band"}),
        risk_band=latest_band,
        loading_history=loading_history,
        maintenance_history=maintenance_history,
    )
