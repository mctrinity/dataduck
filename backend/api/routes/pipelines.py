"""Approved pipeline discovery endpoints."""

from fastapi import APIRouter

from backend.api.config import API_PREFIX
from backend.api.schemas.errors import ErrorResponse
from backend.api.schemas.pipelines import PipelineResponse
from backend.api.services.pipeline_service import PipelineService

router = APIRouter(
    prefix=f"{API_PREFIX}/pipelines",
    tags=["Pipelines"],
)

service = PipelineService()


@router.get(
    "",
    response_model=list[PipelineResponse],
    responses={
        500: {"model": ErrorResponse},
    },
)
def list_pipelines() -> list[PipelineResponse]:
    """List approved pipeline configurations."""
    return service.list_pipelines()
