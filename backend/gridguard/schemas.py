"""Request and generated model-report schemas for the synthetic API."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PlanStatus = Literal["Pending", "Approved", "Scheduled", "Completed", "Deferred"]


class PlanUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: PlanStatus
    expected_status: PlanStatus | None = None
    reviewed_by: str = Field(min_length=2, max_length=80)

    @field_validator("reviewed_by")
    @classmethod
    def valid_reviewer(cls, name: str) -> str:
        # Require an initial letter so reviewer names cannot become CSV formulas.
        if not name[0].isalpha() or any(
            not (character.isalpha() or character in " .'-’") for character in name
        ):
            raise ValueError("Use letters, spaces, periods, apostrophes or hyphens")
        return name


class Metrics(BaseModel):
    average_precision: float = Field(ge=0, le=1)
    precision_at_20: float = Field(ge=0, le=1)
    recall_at_50: float = Field(ge=0, le=1)
    roc_auc: float | None = Field(ge=0, le=1)


class ModelReport(BaseModel):
    source_kind: Literal["synthetic"]
    label: str
    model_version: str
    as_of: date
    training_assets: int = Field(gt=0)
    validation_assets: int = Field(gt=0)
    comparison: dict[str, Metrics]
    selected: Literal["logistic_regression", "prior_rate_baseline"]
    limitations: list[str]
    eda: dict
