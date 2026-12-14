"""API schemas for uploaded datasets."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DatasetResponse(BaseModel):
    """Describe an uploaded and validated dataset."""

    model_config = ConfigDict(extra="forbid")

    dataset_id: UUID
    filename: str
    uploaded_at: datetime
    file_size_bytes: int = Field(gt=0)
    encoding: str
    delimiter: str
    row_count: int = Field(gt=0)
    column_count: int = Field(gt=0)
    columns: list[str]
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
