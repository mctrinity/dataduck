"""API schemas for application health and service information."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    """Represent application liveness."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"] = "ok"


class ReadinessResponse(BaseModel):
    """Represent application readiness and dependency checks."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ready", "not_ready"]
    checks: dict[str, bool]


class ApplicationInfoResponse(BaseModel):
    """Describe the DataDuck application and its capabilities."""

    model_config = ConfigDict(extra="forbid")

    name: str
    version: str
    description: str
    api_version: str
    supported_stages: list[str]
    supported_formats: list[str]
    max_upload_size_bytes: int
