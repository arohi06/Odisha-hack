"""Shared Pydantic schemas for errors, pagination, and domain literals."""

from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field

RiskBand = Literal["low", "medium", "high"]

T = TypeVar("T")


class ErrorDetail(BaseModel):
    """Machine-readable error payload nested inside ErrorResponse."""

    code: str = Field(..., examples=["TRANSFORMER_NOT_FOUND"])
    message: str = Field(..., examples=["Transformer 'TX-999' was not found."])
    details: Any = Field(default=None)


class ErrorResponse(BaseModel):
    """Consistent error envelope returned for all 4xx and 5xx responses."""

    error: ErrorDetail


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard pagination wrapper for list endpoints."""

    items: list[T]
    total: int = Field(..., ge=0, description="Total matching records before pagination.")
    page: int = Field(..., ge=1, description="Current 1-based page number.")
    page_size: int = Field(..., ge=1, le=100, description="Maximum items per page.")
