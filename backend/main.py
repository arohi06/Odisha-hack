"""FastAPI application factory, CORS setup, router registration, and error handlers."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import Settings, get_settings
from backend.core.errors import register_exception_handlers
from backend.routes import health, predictions, transformers


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance.

    Accepting an optional `settings` argument makes it easy to override
    configuration in pytest without mutating global environment state.
    """
    active_settings = settings or get_settings()

    application = FastAPI(
        title=active_settings.app_name,
        version=active_settings.app_version,
        description=(
            "Decision-support API for ranking distribution transformers by "
            "maintenance attention priority within a fixed future horizon."
        ),
    )

    # Allow the React + Vite frontend to call this API directly
    application.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register consistent JSON error handlers before routes handle requests
    register_exception_handlers(application)

    # Register route modules
    application.include_router(health.router)
    application.include_router(transformers.router)
    application.include_router(predictions.router)

    return application


app = create_app()
