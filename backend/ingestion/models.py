"""Data models for dataset ingestion."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class DatasetMetadata:
    """Metadata describing an ingested dataset."""

    filename: str
    file_size_bytes: int
    encoding: str
    delimiter: str
    row_count: int
    column_count: int
    columns: tuple[str, ...]
    sha256: str


@dataclass
class IngestionResult:
    """An ingested dataset and its associated metadata."""

    dataframe: pd.DataFrame
    metadata: DatasetMetadata
