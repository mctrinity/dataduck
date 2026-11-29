"""Data models for dataset profiling."""

from dataclasses import dataclass
from typing import Literal

InferredDataType = Literal[
    "empty",
    "text",
    "integer",
    "decimal",
    "date",
    "boolean",
    "mixed",
]


@dataclass(frozen=True)
class ValueFrequency:
    """Frequency of a distinct populated value."""

    value: str
    count: int
    percentage: float


@dataclass(frozen=True)
class ColumnProfile:
    """Profiling statistics for an individual column."""

    name: str
    inferred_type: InferredDataType
    total_count: int
    missing_count: int
    populated_count: int
    completeness_percentage: float
    distinct_count: int
    unique_count: int
    min_length: int | None
    max_length: int | None
    average_length: float | None
    whitespace_count: int
    top_values: tuple[ValueFrequency, ...]
    top_patterns: tuple[ValueFrequency, ...]
    capitalization_distribution: tuple[ValueFrequency, ...]


@dataclass(frozen=True)
class DatasetProfile:
    """Dataset-level profiling statistics."""

    row_count: int
    column_count: int
    total_cells: int
    missing_cells: int
    populated_cells: int
    completeness_percentage: float
    duplicate_count: int
    unique_record_count: int
    memory_usage_bytes: int


@dataclass(frozen=True)
class ProfileResult:
    """Complete dataset and column profiling results."""

    dataset: DatasetProfile
    columns: tuple[ColumnProfile, ...]
