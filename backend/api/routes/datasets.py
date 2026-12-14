"""Dataset upload and retrieval endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, UploadFile, status

from backend.api.config import API_PREFIX
from backend.api.schemas.datasets import DatasetResponse
from backend.api.schemas.errors import ErrorResponse
from backend.api.services.dataset_service import DatasetService

router = APIRouter(
    prefix=f"{API_PREFIX}/datasets",
    tags=["Datasets"],
)

service = DatasetService()


@router.post(
    "",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        415: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def upload_dataset(
    file: Annotated[UploadFile, File(...)],
) -> DatasetResponse:
    """Upload and validate a CSV dataset."""
    return service.upload(
        filename=file.filename or "",
        stream=file.file,
    )


@router.get(
    "/{dataset_id}",
    response_model=DatasetResponse,
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def get_dataset(dataset_id: UUID) -> DatasetResponse:
    """Retrieve metadata for an uploaded dataset."""
    return service.get(dataset_id)
