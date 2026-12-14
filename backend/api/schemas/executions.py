"""API schemas for pipeline execution requests and responses."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ExecutionRequest(BaseModel):
    """Request execution of an approved pipeline."""

    model_config = ConfigDict(extra="forbid")

    dataset_id: UUID
    pipeline_id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-z][a-z0-9_]*$",
    )


class ExecutionStatisticsResponse(BaseModel):
    """Summarize pipeline execution statistics."""

    model_config = ConfigDict(extra="forbid")

    original_records: int = Field(ge=0)
    final_records: int = Field(ge=0)
    column_count: int = Field(ge=0)
    stages_configured: int = Field(ge=0)
    stages_completed: int = Field(ge=0)
    stages_skipped: int = Field(ge=0)
    stages_failed: int = Field(ge=0)
    stages_pending: int = Field(ge=0)
    validation_violations: int = Field(ge=0)
    removed_records: int
    removal_percentage: float


class ExecutionResponse(BaseModel):
    """Describe the outcome of a pipeline execution."""

    model_config = ConfigDict(extra="forbid")

    execution_id: UUID
    dataset_id: UUID
    pipeline_id: str
    pipeline_name: str

    status: Literal[
        "completed",
        "completed_with_violations",
        "failed",
    ]

    started_at: datetime
    finished_at: datetime
    duration_seconds: float = Field(ge=0)
    duration_scope: Literal["processing_excluding_output_export"]

    is_successful: bool
    has_violations: bool

    statistics: ExecutionStatisticsResponse

    dataset_available: bool
    report_available: bool

    error: str | None = None
