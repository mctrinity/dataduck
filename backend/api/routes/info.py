"""Application information and capability discovery."""

from fastapi import APIRouter

from backend.api.config import (
    API_PREFIX,
    APP_DESCRIPTION,
    APP_NAME,
    APP_VERSION,
    MAX_UPLOAD_SIZE_BYTES,
)
from backend.api.schemas.system import ApplicationInfoResponse
from backend.pipeline import list_stages

router = APIRouter(
    prefix=API_PREFIX,
    tags=["System"],
)


@router.get(
    "/info",
    response_model=ApplicationInfoResponse,
)
def application_info() -> ApplicationInfoResponse:
    """Return application information and supported capabilities."""
    return ApplicationInfoResponse(
        name=APP_NAME,
        version=APP_VERSION,
        description=APP_DESCRIPTION,
        api_version="v1",
        supported_stages=list(list_stages()),
        supported_formats=["csv"],
        max_upload_size_bytes=MAX_UPLOAD_SIZE_BYTES,
    )
