"""Pipeline execution and retrieval endpoints."""

from uuid import UUID

from fastapi import APIRouter, status
from fastapi.responses import FileResponse

from backend.api.config import API_PREFIX
from backend.api.schemas.errors import ErrorResponse
from backend.api.schemas.executions import (
    ExecutionRequest,
    ExecutionResponse,
)
from backend.api.services.pipeline_service import PipelineService

router = APIRouter(
    prefix=f"{API_PREFIX}/executions",
    tags=["Executions"],
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)

service = PipelineService()


@router.post(
    "",
    response_model=ExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
    },
)
def execute_pipeline(
    request: ExecutionRequest,
) -> ExecutionResponse:
    """Execute an approved pipeline against an uploaded dataset."""
    return service.execute(request)


@router.get(
    "/{execution_id}",
    response_model=ExecutionResponse,
)
def get_execution(
    execution_id: UUID,
) -> ExecutionResponse:
    """Retrieve a previously recorded pipeline execution."""
    return service.get(execution_id)


@router.get(
    "/{execution_id}/report",
    response_class=FileResponse,
    responses={
        200: {
            "content": {"application/json": {"schema": {"type": "object"}}},
            "description": "Pipeline execution report.",
        }
    },
)
def download_report(
    execution_id: UUID,
) -> FileResponse:
    """Download the pipeline execution report."""
    path = service.get_report_path(execution_id)

    return FileResponse(
        path=path,
        media_type="application/json",
        filename=f"{execution_id}-report.json",
    )


@router.get(
    "/{execution_id}/dataset",
    response_class=FileResponse,
    responses={
        200: {
            "content": {
                "text/csv": {
                    "schema": {
                        "type": "string",
                        "format": "binary",
                    }
                }
            },
            "description": "Processed CSV dataset.",
        }
    },
)
def download_dataset(
    execution_id: UUID,
) -> FileResponse:
    """Download the processed CSV dataset."""
    path = service.get_dataset_path(execution_id)

    return FileResponse(
        path=path,
        media_type="text/csv",
        filename=f"{execution_id}-dataset.csv",
    )
