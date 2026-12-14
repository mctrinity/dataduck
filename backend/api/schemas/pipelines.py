"""API schemas for available pipeline configurations."""

from pydantic import BaseModel, ConfigDict


class PipelineResponse(BaseModel):
    """Describe an approved pipeline configuration."""

    model_config = ConfigDict(extra="forbid")

    pipeline_id: str
    name: str
    stages: list[str]
