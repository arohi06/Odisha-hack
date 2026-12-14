"""Endpoints for running predictions, viewing rankings, and inspecting a prediction."""

from fastapi import APIRouter, Body, Depends, Query, status

from backend.core.config import Settings, get_settings
from backend.core.errors import (
    PredictionNotFoundError,
    ServiceUnavailableError,
    TransformerNotFoundError,
)
from backend.schemas.common import ErrorResponse, RiskBand
from backend.schemas.prediction import (
    Prediction,
    PredictionRankingsResponse,
    PredictionRunRequest,
    PredictionRunSummary,
)
from backend.schemas.transformer import Transformer
from backend.services.prediction_service import (
    PredictionService,
    get_prediction_service,
)
from backend.services.ranking_service import RankingService, get_ranking_service
from backend.services.repository import (
    TransformerFilters,
    TransformerRepository,
    get_repository,
)

router = APIRouter(prefix="/predictions", tags=["predictions"])


def _fetch_target_transformers(
    repo: TransformerRepository,
    transformer_ids: list[str] | None,
) -> list[Transformer]:
    """Fetch either the requested transformer IDs or all transformers via pagination."""
    if transformer_ids is not None:
        records: list[Transformer] = []
        for tx_id in transformer_ids:
            tx = repo.get_transformer(tx_id)
            if tx is None:
                raise TransformerNotFoundError(tx_id)
            records.append(tx)
        return records

    all_records: list[Transformer] = []
    page = 1
    page_size = 100
    while True:
        batch, total = repo.list_transformers(
            TransformerFilters(), page=page, page_size=page_size
        )
        all_records.extend(batch)
        if len(all_records) >= total or not batch:
            break
        page += 1
    return all_records


@router.post(
    "/run",
    response_model=PredictionRunSummary,
    status_code=status.HTTP_200_OK,
    summary="Run predictive maintenance scoring batch",
    responses={
        404: {"model": ErrorResponse, "description": "Requested transformer ID not found."},
        422: {"model": ErrorResponse, "description": "Invalid request body."},
        503: {
            "model": ErrorResponse,
            "description": "AI prediction service or database unavailable.",
        },
    },
)
def run_predictions(
    request: PredictionRunRequest | None = Body(default=None),
    repo: TransformerRepository = Depends(get_repository),
    prediction_service: PredictionService = Depends(get_prediction_service),
    ranking_service: RankingService = Depends(get_ranking_service),
    settings: Settings = Depends(get_settings),
) -> PredictionRunSummary:
    """Fetch transformers, run the AI prediction adapter, assign risk bands, and store."""
    horizon_days = (
        request.horizon_days
        if request is not None and request.horizon_days is not None
        else settings.horizon_days
    )
    target_ids = request.transformer_ids if request is not None else None
    records = _fetch_target_transformers(repo, target_ids)

    try:
        raw_results = prediction_service.predict(records, horizon_days=horizon_days)
    except ServiceUnavailableError:
        raise
    except Exception as exc:
        # Wrap unexpected AI module failures as 503 without leaking internals
        raise ServiceUnavailableError(
            "AI prediction service failed to process the request.",
            code="AI_SERVICE_UNAVAILABLE",
        ) from exc

    if len(raw_results) != len(records):
        raise ServiceUnavailableError(
            "AI prediction service returned an unexpected number of results.",
            code="AI_SERVICE_UNAVAILABLE",
        )

    return ranking_service.store_run(
        raw_results=raw_results,
        horizon_days=horizon_days,
        settings=settings,
    )


# Register /rankings BEFORE /{prediction_id} so "rankings" is not captured as an ID
@router.get(
    "/rankings",
    response_model=PredictionRankingsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get ranked transformer attention list",
    responses={
        422: {"model": ErrorResponse, "description": "Invalid query parameter."},
    },
)
def get_prediction_rankings(
    risk_band: RiskBand | None = Query(
        default=None, description="Optional filter by risk band."
    ),
    limit: int | None = Query(
        default=None, ge=1, le=100, description="Maximum ranked items to return."
    ),
    ranking_service: RankingService = Depends(get_ranking_service),
    settings: Settings = Depends(get_settings),
) -> PredictionRankingsResponse:
    """Return transformers sorted by risk_score descending (ties by transformer_id)."""
    return ranking_service.get_rankings(
        settings=settings,
        risk_band=risk_band,
        limit=limit,
    )


@router.get(
    "/{prediction_id}",
    response_model=Prediction,
    status_code=status.HTTP_200_OK,
    summary="Get a single prediction by ID",
    responses={
        404: {"model": ErrorResponse, "description": "Prediction ID not found."},
    },
)
def get_prediction_by_id(
    prediction_id: str,
    ranking_service: RankingService = Depends(get_ranking_service),
) -> Prediction:
    """Return one prediction with its contributing factors and recommended checks."""
    prediction = ranking_service.get_prediction(prediction_id)
    if prediction is None:
        raise PredictionNotFoundError(prediction_id)
    return prediction
