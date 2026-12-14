"""FastAPI application entry point for DataDuck."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.config import (
    APP_DESCRIPTION,
    APP_NAME,
    APP_VERSION,
    EXECUTIONS_DIRECTORY,
    MAX_REQUEST_SIZE_BYTES,
    PROCESSED_DIRECTORY,
    UPLOADS_DIRECTORY,
)
from backend.api.error_handlers import register_error_handlers
from backend.api.middleware import RequestSizeLimitMiddleware
from backend.api.routes import (
    datasets,
    executions,
    health,
    info,
    pipelines,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Initialize required application resources."""
    for directory in (
        UPLOADS_DIRECTORY,
        PROCESSED_DIRECTORY,
        EXECUTIONS_DIRECTORY,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    logger.info("DataDuck storage initialization completed.")

    yield

    logger.info("DataDuck application shutdown completed.")


def create_app() -> FastAPI:
    """Create and configure the DataDuck API application."""
    application = FastAPI(
        title=APP_NAME,
        description=APP_DESCRIPTION,
        version=APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        RequestSizeLimitMiddleware,
        max_bytes=MAX_REQUEST_SIZE_BYTES,
    )

    register_error_handlers(application)

    application.include_router(health.router)
    application.include_router(info.router)
    application.include_router(datasets.router)
    application.include_router(pipelines.router)
    application.include_router(executions.router)

    return application


app = create_app()
