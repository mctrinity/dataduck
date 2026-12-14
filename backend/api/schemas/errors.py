"""API schemas for standardized error responses."""

from pydantic import BaseModel, ConfigDict


class ErrorResponse(BaseModel):
    """Represent a sanitized API error."""

    model_config = ConfigDict(extra="forbid")

    detail: str
