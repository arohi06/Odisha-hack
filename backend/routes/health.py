"""Health-check endpoint for service readiness and version inspection."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from backend.core.config import Settings, get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Response payload for GET /health."""

    status: str
    version: str


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Service health check",
    responses={
        200: {
            "description": "API is reachable and configured.",
            "content": {
                "application/json": {
                    "example": {"status": "ok", "version": "0.1.0"}
                }
            },
        }
    },
)
def get_health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return service status and current API version."""
    return HealthResponse(status="ok", version=settings.app_version)
