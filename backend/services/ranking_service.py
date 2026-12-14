"""Risk banding, deterministic ranking, and in-memory storage of prediction runs."""

from datetime import datetime, timezone
from uuid import uuid4

from backend.core.config import Settings
from backend.schemas.common import RiskBand
from backend.schemas.prediction import (
    Prediction,
    PredictionRankingsResponse,
    PredictionRunSummary,
    RankedPredictionItem,
)
from backend.services.prediction_service import RawPredictionResult


def assign_risk_band(risk_score: float, settings: Settings) -> RiskBand:
    """Map a normalized risk_score in [0, 1] to a risk band using configured thresholds."""
    if risk_score >= settings.risk_threshold_high:
        return "high"
    if risk_score >= settings.risk_threshold_medium:
        return "medium"
    return "low"


class RankingService:
    """Orchestrates risk-band assignment, sorting, and latest-run prediction storage."""

    def __init__(self) -> None:
        self._latest_run_id: str | None = None
        self._latest_horizon_days: int | None = None
        self._latest_predictions: list[Prediction] = []
        self._predictions_by_id: dict[str, Prediction] = {}
        self._latest_risk_bands: dict[str, RiskBand] = {}

    def clear(self) -> None:
        """Reset stored runs (useful in tests to verify empty-state behavior)."""
        self._latest_run_id = None
        self._latest_horizon_days = None
        self._latest_predictions = []
        self._predictions_by_id.clear()
        self._latest_risk_bands.clear()

    def store_run(
        self,
        raw_results: list[RawPredictionResult],
        horizon_days: int,
        settings: Settings,
    ) -> PredictionRunSummary:
        """Assign risk bands, sort deterministically, and persist the latest batch."""
        generated_at = datetime.now(timezone.utc)
        run_id = f"run-{generated_at.strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:6]}"

        # Sort by risk_score descending, breaking ties by transformer_id ascending
        ordered_raw = sorted(
            raw_results,
            key=lambda item: (-item.risk_score, item.transformer_id),
        )

        predictions: list[Prediction] = []
        risk_bands: dict[str, RiskBand] = {}

        for raw in ordered_raw:
            band = assign_risk_band(raw.risk_score, settings)
            prediction_id = f"{run_id}-{raw.transformer_id}"
            pred = Prediction(
                prediction_id=prediction_id,
                transformer_id=raw.transformer_id,
                risk_score=raw.risk_score,
                risk_band=band,
                horizon_days=horizon_days,
                generated_at=generated_at,
                top_factors=raw.top_factors,
                recommended_checks=raw.recommended_checks,
                model_version=raw.model_version,
                is_demo=raw.is_demo,
                disclaimer=settings.prediction_disclaimer,
            )
            predictions.append(pred)
            self._predictions_by_id[prediction_id] = pred
            risk_bands[raw.transformer_id] = band

        # Replace the active ranking view with this single-horizon batch
        self._latest_run_id = run_id
        self._latest_horizon_days = horizon_days
        self._latest_predictions = predictions
        self._latest_risk_bands = risk_bands

        model_version = (
            predictions[0].model_version if predictions else settings.model_version_stub
        )
        is_demo = predictions[0].is_demo if predictions else settings.use_stub_prediction

        return PredictionRunSummary(
            run_id=run_id,
            count=len(predictions),
            horizon_days=horizon_days,
            generated_at=generated_at,
            model_version=model_version,
            is_demo=is_demo,
            disclaimer=settings.prediction_disclaimer,
        )

    def get_latest_risk_bands(self) -> dict[str, RiskBand]:
        """Return transformer_id -> risk_band from the most recent prediction run."""
        return dict(self._latest_risk_bands)

    def get_rankings(
        self,
        settings: Settings,
        risk_band: RiskBand | None = None,
        limit: int | None = None,
    ) -> PredictionRankingsResponse:
        """Return the ranked list from the latest run, or a helpful empty response."""
        if self._latest_run_id is None:
            return PredictionRankingsResponse(
                items=[],
                total=0,
                horizon_days=settings.horizon_days,
                run_id=None,
                message=(
                    "No prediction run exists yet. Call POST /predictions/run "
                    "to generate rankings."
                ),
                is_demo=settings.use_stub_prediction,
                disclaimer=settings.prediction_disclaimer,
            )

        # Assign 1-based global rank on the full sorted batch before optional filtering
        ranked_all = [
            RankedPredictionItem(
                rank=idx,
                prediction_id=pred.prediction_id,
                transformer_id=pred.transformer_id,
                risk_score=pred.risk_score,
                risk_band=pred.risk_band,
                horizon_days=pred.horizon_days,
                top_factors=pred.top_factors,
                recommended_checks=pred.recommended_checks,
                generated_at=pred.generated_at,
                model_version=pred.model_version,
                is_demo=pred.is_demo,
                disclaimer=pred.disclaimer,
            )
            for idx, pred in enumerate(self._latest_predictions, start=1)
        ]

        filtered = (
            [item for item in ranked_all if item.risk_band == risk_band]
            if risk_band is not None
            else ranked_all
        )
        total = len(filtered)
        if limit is not None:
            filtered = filtered[:limit]

        is_demo = (
            self._latest_predictions[0].is_demo
            if self._latest_predictions
            else settings.use_stub_prediction
        )

        return PredictionRankingsResponse(
            items=filtered,
            total=total,
            horizon_days=self._latest_horizon_days or settings.horizon_days,
            run_id=self._latest_run_id,
            message=None,
            is_demo=is_demo,
            disclaimer=settings.prediction_disclaimer,
        )

    def get_prediction(self, prediction_id: str) -> Prediction | None:
        """Look up a single stored prediction by prediction_id."""
        return self._predictions_by_id.get(prediction_id)


_ranking_service = RankingService()


def get_ranking_service() -> RankingService:
    """FastAPI dependency returning the shared RankingService instance."""
    return _ranking_service
