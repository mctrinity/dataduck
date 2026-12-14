"""Application liveness and readiness endpoints."""

from pathlib import Path
from tempfile import TemporaryFile

from fastapi import APIRouter, Response, status

from backend.api.config import (
    APPROVED_PIPELINES,
    EXECUTIONS_DIRECTORY,
    PIPELINES_DIRECTORY,
    PROCESSED_DIRECTORY,
    UPLOADS_DIRECTORY,
)
from backend.api.schemas.errors import ErrorResponse
from backend.api.schemas.system import (
    HealthResponse,
    ReadinessResponse,
)
from backend.pipeline import PipelineError, load_config

router = APIRouter(tags=["System"])


def storage_writable(directory: Path) -> bool:
    """Check whether a storage directory supports file writes."""
    if not directory.is_dir():
        return False

    try:
        with TemporaryFile(mode="w+b", dir=directory) as stream:
            stream.write(b"dataduck-readiness")
            stream.flush()

        return True

    except OSError:
        return False


def pipeline_config_valid(path: Path) -> bool:
    """Check whether an approved pipeline configuration is valid."""
    try:
        load_config(path)
        return True

    except (PipelineError, OSError):
        return False


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={
        500: {"model": ErrorResponse},
    },
)
def health() -> HealthResponse:
    """Check whether the application is running."""
    return HealthResponse()


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={
        503: {
            "model": ReadinessResponse,
            "description": "Service not ready",
        },
        500: {"model": ErrorResponse},
    },
)
def readiness(response: Response) -> ReadinessResponse:
    """Check whether required local resources are available."""
    checks = {
        "uploads_directory": UPLOADS_DIRECTORY.is_dir(),
        "processed_directory": PROCESSED_DIRECTORY.is_dir(),
        "executions_directory": EXECUTIONS_DIRECTORY.is_dir(),
        "pipelines_directory": PIPELINES_DIRECTORY.is_dir(),
        "uploads_writable": storage_writable(UPLOADS_DIRECTORY),
        "processed_writable": storage_writable(PROCESSED_DIRECTORY),
        "executions_writable": storage_writable(EXECUTIONS_DIRECTORY),
    }

    for pipeline_id, path in APPROVED_PIPELINES.items():
        checks[f"{pipeline_id}_config"] = pipeline_config_valid(path)

    ready = all(checks.values())

    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status="ready" if ready else "not_ready",
        checks=checks,
    )
