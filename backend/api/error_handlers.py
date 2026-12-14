"""Centralized exception handling for the DataDuck API."""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response

from backend.api.exceptions import (
    APIError,
    ArtifactNotFoundError,
    DatasetIntegrityError,
    DatasetNotFoundError,
    EmptyUploadError,
    ExecutionNotFoundError,
    InvalidDatasetError,
    PipelineNotFoundError,
    PipelineServiceError,
    StorageError,
    UnsupportedFileTypeError,
    UploadTooLargeError,
)
from backend.api.schemas.errors import ErrorResponse

logger = logging.getLogger(__name__)

ERROR_MAPPING = {
    EmptyUploadError: (400, "Uploaded dataset is empty."),
    DatasetNotFoundError: (404, "Dataset not found."),
    PipelineNotFoundError: (404, "Requested pipeline is not available."),
    ExecutionNotFoundError: (404, "Pipeline execution not found."),
    ArtifactNotFoundError: (404, "Requested artifact is unavailable."),
    UploadTooLargeError: (413, "Dataset exceeds the maximum upload size."),
    UnsupportedFileTypeError: (415, "Only CSV files are supported."),
    InvalidDatasetError: (422, "Uploaded file is not a valid CSV dataset."),
    DatasetIntegrityError: (500, "Stored dataset integrity verification failed."),
    StorageError: (500, "Storage operation failed."),
    PipelineServiceError: (500, "Pipeline operation failed."),
}


def error_response(
    status_code: int,
    detail: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build a standardized error response."""
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(detail=detail).model_dump(),
        headers=headers,
    )


async def api_error_handler(
    request: Request,
    exc: APIError,
) -> JSONResponse:
    """Handle known service-level exceptions."""
    status_code, detail = ERROR_MAPPING.get(
        type(exc),
        (500, "Internal server error."),
    )

    if status_code >= 500:
        logger.error(
            "API service failure: method=%s exception=%s",
            request.method,
            type(exc).__name__,
        )

    return error_response(status_code, detail)


async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return validation errors without exposing submitted values."""
    return error_response(422, "Request validation failed.")


async def http_error_handler(
    request: Request,
    exc: HTTPException,
) -> Response:
    """Return sanitized HTTP errors and preserve required headers."""
    if exc.status_code in {204, 304} or exc.status_code < 200:
        return Response(
            status_code=exc.status_code,
            headers=exc.headers,
        )

    if exc.status_code >= 500:
        logger.error(
            "HTTP server failure: method=%s status=%s",
            request.method,
            exc.status_code,
        )
        detail = "Internal server error."
    else:
        try:
            detail = HTTPStatus(exc.status_code).phrase
        except ValueError:
            detail = "HTTP request failed."

    return error_response(
        exc.status_code,
        detail,
        headers=exc.headers,
    )


async def unexpected_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle unexpected failures without exposing internal details."""
    logger.error(
        "Unexpected API failure: method=%s exception=%s",
        request.method,
        type(exc).__name__,
    )

    return error_response(500, "Internal server error.")


def register_error_handlers(application: FastAPI) -> None:
    """Register application-wide exception handlers."""
    application.add_exception_handler(APIError, api_error_handler)
    application.add_exception_handler(
        RequestValidationError,
        validation_error_handler,
    )
    application.add_exception_handler(HTTPException, http_error_handler)
    application.add_exception_handler(Exception, unexpected_error_handler)
