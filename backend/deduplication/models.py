"""Data models for the deduplication engine."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class DeduplicationConfig:
    """Configuration for exact record deduplication."""

    name: str
    matching_columns: tuple[str, ...] | None = None
    strategy: str = "keep_first"


@dataclass(frozen=True)
class DuplicateGroup:
    """Group of records sharing the same matching values."""

    group_id: int
    matching_values: tuple[str | None, ...]
    row_positions: tuple[int, ...]
    survivor_position: int
    removed_positions: tuple[int, ...]


@dataclass(frozen=True)
class DeduplicationAudit:
    """Audit entry linking a removed record to its survivor."""

    group_id: int
    removed_position: int
    survivor_position: int
    matching_values: tuple[str | None, ...]
    strategy: str


@dataclass(frozen=True)
class DeduplicationStatistics:
    """Dataset-level deduplication statistics."""

    original_records: int
    retained_records: int
    removed_records: int
    column_count: int
    duplicate_groups: int
    duplicate_records: int
    unique_records: int

    @property
    def removal_percentage(self) -> float:
        """Percentage of original records removed."""

        if self.original_records == 0:
            return 0.0

        return round(
            self.removed_records / self.original_records * 100,
            2,
        )

    @property
    def duplicate_percentage(self) -> float:
        """Percentage of records belonging to duplicate groups."""

        if self.original_records == 0:
            return 0.0

        return round(
            self.duplicate_records / self.original_records * 100,
            2,
        )


@dataclass(frozen=True)
class DeduplicationResult:
    """Result returned by the deduplication engine."""

    dataframe: pd.DataFrame
    config_name: str
    matching_columns: tuple[str, ...]
    strategy: str
    statistics: DeduplicationStatistics
    groups: tuple[DuplicateGroup, ...]
    audit: tuple[DeduplicationAudit, ...]

    @property
    def has_duplicates(self) -> bool:
        """Indicate whether duplicate records were detected."""

        return self.statistics.duplicate_groups > 0
