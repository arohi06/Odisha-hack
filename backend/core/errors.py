"""Custom exceptions and consistent JSON error responses for the API."""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


def error_payload(
    code: str,
    message: str,
    details: Any = None,
) -> dict[str, Any]:
    """Build the single standard error envelope returned by all error handlers."""
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
        }
    }


class AppError(Exception):
    """Base application exception carrying an HTTP status and machine-readable code."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


class TransformerNotFoundError(AppError):
    """Raised when a requested transformer ID does not exist."""

    def __init__(self, transformer_id: str) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="TRANSFORMER_NOT_FOUND",
            message=f"Transformer '{transformer_id}' was not found.",
            details={"transformer_id": transformer_id},
        )


class PredictionNotFoundError(AppError):
    """Raised when a requested prediction ID does not exist."""

    def __init__(self, prediction_id: str) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="PREDICTION_NOT_FOUND",
            message=f"Prediction '{prediction_id}' was not found.",
            details={"prediction_id": prediction_id},
        )


class ServiceUnavailableError(AppError):
    """Raised when the AI prediction service or database repository fails."""

    def __init__(
        self,
        message: str = "A downstream service is currently unavailable.",
        *,
        code: str = "SERVICE_UNAVAILABLE",
        details: Any = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code=code,
            message=message,
            details=details,
        )


def _sanitize_validation_errors(errors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert Pydantic error dicts into JSON-safe summaries without raw exception objects."""
    sanitized: list[dict[str, Any]] = []
    for err in errors:
        sanitized.append(
            {
                "loc": [str(part) for part in err.get("loc", [])],
                "msg": str(err.get("msg", "Invalid value")),
                "type": str(err.get("type", "validation_error")),
            }
        )
    return sanitized


async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    """Handle domain and service exceptions using the standard error envelope."""
    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(
            code=exc.code,
            message=exc.message,
            details=exc.details,
        ),
    )


async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Reformat FastAPI/Pydantic 422 validation errors into the standard error shape."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_payload(
            code="VALIDATION_ERROR",
            message="Request validation failed.",
            details=_sanitize_validation_errors(list(exc.errors())),
        ),
    )


async def http_exception_handler(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Reformat Starlette/FastAPI HTTPExceptions (e.g. unknown route 404) consistently."""
    code = "NOT_FOUND" if exc.status_code == status.HTTP_404_NOT_FOUND else "HTTP_ERROR"
    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(
            code=code,
            message=str(exc.detail),
            details=None,
        ),
    )


async def unhandled_exception_handler(
    _request: Request, exc: Exception
) -> JSONResponse:
    """Catch unexpected errors without leaking stack traces to API callers."""
    logger.exception("Unhandled exception while processing request", exc_info=exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_payload(
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal error occurred.",
            details=None,
        ),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all exception handlers to the FastAPI application."""
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
