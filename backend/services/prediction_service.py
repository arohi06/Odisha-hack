"""AI prediction service Protocol and deterministic rule-based stub."""

from dataclasses import dataclass
from datetime import date
from typing import Protocol, runtime_checkable

from fastapi import Depends

from backend.core.config import Settings, get_settings
from backend.core.errors import ServiceUnavailableError
from backend.schemas.prediction import FactorContribution
from backend.schemas.transformer import Transformer


@dataclass(frozen=True)
class RawPredictionResult:
    """Intermediate prediction output returned by PredictionService before risk banding."""

    transformer_id: str
    risk_score: float
    top_factors: list[FactorContribution]
    recommended_checks: list[str]
    model_version: str
    is_demo: bool


@runtime_checkable
class PredictionService(Protocol):
    """Contract wrapping Arohi's `predict_transformers(records)` function."""

    def predict(
        self,
        records: list[Transformer],
        horizon_days: int,
    ) -> list[RawPredictionResult]:
        """Score each transformer record for the given horizon.

        Must return exactly one RawPredictionResult per input transformer.
        """
        ...


class StubPredictionService:
    """Deterministic rule-based stub scorer for demo and testing use."""

    def __init__(self, model_version: str = "stub-0.1") -> None:
        self._model_version = model_version
        self._should_fail = False

    def set_should_fail(self, should_fail: bool) -> None:
        """Test helper to force a 503 AI_SERVICE_UNAVAILABLE error."""
        self._should_fail = should_fail

    def predict(
        self,
        records: list[Transformer],
        horizon_days: int,
    ) -> list[RawPredictionResult]:
        if self._should_fail:
            raise ServiceUnavailableError(
                "AI prediction service is currently unavailable.",
                code="AI_SERVICE_UNAVAILABLE",
            )

        today = date(2026, 12, 1)
        results: list[RawPredictionResult] = []

        for tx in records:
            factors: list[FactorContribution] = []
            checks: list[str] = []

            # 1. Load contribution (up to 0.45)
            if tx.load_pct is not None:
                load_contrib = round(min(0.45, max(0.0, (tx.load_pct - 35.0) / 130.0)), 3)
                if tx.load_pct >= 80.0:
                    checks.append("Verify loading and load trend")
            else:
                load_contrib = 0.12
                checks.append("Verify load logger telemetry availability")
            factors.append(
                FactorContribution(factor="loading_level", contribution=load_contrib)
            )

            # 2. Age contribution (up to 0.25)
            if tx.age_years is not None:
                age_contrib = round(min(0.25, max(0.0, tx.age_years / 100.0)), 3)
                if tx.age_years >= 15.0:
                    checks.append("Inspect for oil leakage")
            else:
                age_contrib = 0.08
                checks.append("Confirm transformer commissioning year")
            factors.append(
                FactorContribution(factor="asset_age", contribution=age_contrib)
            )

            # 3. Maintenance gap contribution (up to 0.20)
            if tx.last_maintenance_date is not None:
                days_since = max(0, (today - tx.last_maintenance_date).days)
                maint_contrib = round(min(0.20, days_since / 4500.0), 3)
                if days_since >= 365:
                    checks.append("Check bushing and terminal connections")
            else:
                maint_contrib = 0.15
                checks.append("Review maintenance history and baseline condition")
            factors.append(
                FactorContribution(factor="maintenance_gap", contribution=maint_contrib)
            )

            # 4. Prior failure history contribution (up to 0.10)
            has_failure = bool(
                tx.failure_history
                and tx.failure_history.strip().lower() not in {"none", "none recorded"}
            )
            failure_contrib = 0.10 if has_failure else 0.0
            if has_failure:
                factors.append(
                    FactorContribution(
                        factor="prior_incident_history", contribution=failure_contrib
                    )
                )
                checks.append("Review prior incident log during field inspection")

            # Slight deterministic adjustment for longer/shorter horizons without mixing runs
            horizon_scale = min(1.1, max(0.85, horizon_days / 90.0))
            raw_score = (load_contrib + age_contrib + maint_contrib + failure_contrib) * horizon_scale
            risk_score = round(min(1.0, max(0.0, raw_score)), 4)

            if not checks:
                checks.append("Continue routine periodic visual inspection")

            # Sort factors descending by contribution for readability
            sorted_factors = sorted(factors, key=lambda f: f.contribution, reverse=True)

            results.append(
                RawPredictionResult(
                    transformer_id=tx.transformer_id,
                    risk_score=risk_score,
                    top_factors=sorted_factors[:3],
                    recommended_checks=checks,
                    model_version=self._model_version,
                    is_demo=True,
                )
            )

        return results


_stub_prediction_service = StubPredictionService()


def get_prediction_service(
    settings: Settings = Depends(get_settings),
) -> PredictionService:
    """FastAPI dependency returning the active PredictionService implementation."""
    if settings.use_stub_prediction:
        return _stub_prediction_service

    # TODO(Arohi): Wrap Arohi's `predict_transformers(records)` here, e.g.:
    #   from ai.predict import predict_transformers
    #   return ArohiPredictionAdapter(predict_transformers)
    raise ServiceUnavailableError(
        "Real AI prediction service is not wired yet. Set USE_STUB_PREDICTION=true.",
        code="AI_SERVICE_UNAVAILABLE",
    )
