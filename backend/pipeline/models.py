"""Data models for configurable pipeline orchestration."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import pandas as pd

from backend.ingestion.models import DatasetMetadata

type StageType = Literal[
    "profiling",
    "cleansing",
    "deduplication",
    "validation",
]

type ExecutionStatus = Literal[
    "pending",
    "running",
    "completed",
    "completed_with_violations",
    "failed",
]

type StageStatus = Literal[
    "pending",
    "running",
    "completed",
    "completed_with_violations",
    "failed",
    "skipped",
]

type ViolationPolicy = Literal["continue", "fail"]


@dataclass(frozen=True)
class InputConfig:
    """Define the source dataset and CSV ingestion settings."""

    path: Path
    encoding: str = "utf-8-sig"
    delimiter: str = ","


@dataclass(frozen=True)
class StageConfig:
    """Define an individual pipeline processing stage."""

    stage: StageType
    name: str
    enabled: bool = True
    config: Path | None = None
    top_n: int = 10
    on_violation: ViolationPolicy = "continue"


@dataclass(frozen=True)
class OutputConfig:
    """Define pipeline output generation settings."""

    directory: Path
    export_dataset: bool = True
    export_report: bool = True
    include_audit: bool = False


@dataclass(frozen=True)
class PipelineConfig:
    """Define the complete pipeline configuration."""

    name: str
    input: InputConfig
    stages: tuple[StageConfig, ...]
    output: OutputConfig


@dataclass(frozen=True)
class StageResult:
    """Describe the execution outcome of an individual stage."""

    stage_index: int
    stage: str
    name: str
    status: StageStatus
    started_at: str | None = None
    finished_at: str | None = None
    duration_seconds: float = 0.0
    input_records: int | None = None
    output_records: int | None = None
    statistics: dict[str, object] = field(default_factory=dict)
    details: dict[str, object] = field(default_factory=dict)
    error: str | None = None


@dataclass(frozen=True)
class PipelineStatistics:
    """Summarize the overall pipeline execution."""

    original_records: int
    final_records: int
    column_count: int
    stages_configured: int
    stages_completed: int
    stages_skipped: int
    stages_failed: int
    validation_violations: int

    @property
    def removed_records(self) -> int:
        """Return the net reduction in dataset records."""
        return self.original_records - self.final_records

    @property
    def removal_percentage(self) -> float:
        """Return the percentage of original records removed."""
        if self.original_records == 0:
            return 0.0

        return round(
            self.removed_records / self.original_records * 100,
            2,
        )


@dataclass(frozen=True)
class PipelineResult:
    """Contain the complete pipeline execution outcome."""

    execution_id: str
    pipeline_name: str
    status: ExecutionStatus
    started_at: str
    finished_at: str
    duration_seconds: float
    dataframe: pd.DataFrame | None
    metadata: DatasetMetadata | None
    statistics: PipelineStatistics
    stages: tuple[StageResult, ...]
    dataset_path: Path | None = None
    report_path: Path | None = None
    error: str | None = None

    @property
    def is_successful(self) -> bool:
        """Return whether pipeline processing completed."""
        return self.status in (
            "completed",
            "completed_with_violations",
        )

    @property
    def has_violations(self) -> bool:
        """Return whether validation violations were detected."""
        return self.statistics.validation_violations > 0
