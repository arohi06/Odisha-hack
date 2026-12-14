"""Application configuration loaded from environment variables and `.env`."""

from functools import lru_cache
import json
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings for the FastAPI backend.

    Values are read from environment variables or a local `.env` file.
    Keeping thresholds and stub flags here prevents business rules from
    being hard-coded inside route handlers.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application metadata
    app_name: str = "Predictive Maintenance of Distribution Transformers API"
    app_version: str = "0.1.0"
    environment: str = "development"

    # CORS: allow the React + Vite dev server by default
    cors_origins: str | list[str] = Field(default=["http://localhost:5173"])

    # Prediction horizon: only one active horizon at a time (default 90 days)
    horizon_days: int = Field(default=90, gt=0, le=365)

    # Configurable risk-band thresholds (medium <= score < high -> "medium", >= high -> "high")
    risk_threshold_medium: float = Field(default=0.4, ge=0.0, le=1.0)
    risk_threshold_high: float = Field(default=0.7, ge=0.0, le=1.0)

    # Adapter toggles: swap to False once Nidhi's DB and Arohi's ML module are ready
    use_stub_repository: bool = True
    use_stub_prediction: bool = True

    # Database connection string for Nidhi's SQLite repository (no secrets committed)
    database_url: str = "sqlite:///./transformers.db"

    # Illustrative stub metadata and mandatory human-review disclaimer
    model_version_stub: str = "stub-0.1"
    prediction_disclaimer: str = (
        "Decision support only. Risk scores and recommended checks are advisory "
        "and do not represent a guaranteed failure or an approved work order. "
        "Human engineering review is required before scheduling maintenance."
    )

    @field_validator("cors_origins", mode="after")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Support both JSON arrays and comma-separated origin strings in `.env`."""
        if isinstance(value, list):
            return [origin.strip() for origin in value if origin.strip()]
        stripped = value.strip()
        if not stripped:
            return []
        if stripped.startswith("["):
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                return [str(origin).strip() for origin in parsed if str(origin).strip()]
        return [origin.strip() for origin in stripped.split(",") if origin.strip()]

    @model_validator(mode="after")
    def validate_risk_thresholds(self) -> "Settings":
        """Ensure medium threshold is strictly lower than high threshold."""
        if self.risk_threshold_medium >= self.risk_threshold_high:
            raise ValueError(
                "risk_threshold_medium must be strictly less than risk_threshold_high"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance for FastAPI dependency injection."""
    return Settings()
