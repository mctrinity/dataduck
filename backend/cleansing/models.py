"""Data models for cleansing configuration and results."""

from dataclasses import dataclass, field

import pandas as pd


@dataclass(frozen=True)
class CleansingRule:
    """Define a transformation for a specific column."""

    column: str
    operation: str
    parameters: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class CleansingConfig:
    """Define an ordered collection of cleansing rules."""

    name: str
    rules: tuple[CleansingRule, ...]


@dataclass(frozen=True)
class ChangeRecord:
    """Record an individual value transformation."""

    rule_index: int
    row_position: int
    column: str
    operation: str
    original_value: str
    cleansed_value: str


@dataclass(frozen=True)
class RuleStatistics:
    """Summarize the execution of an individual rule."""

    rule_index: int
    column: str
    operation: str
    cells_evaluated: int
    null_cells_skipped: int
    empty_cells_skipped: int
    change_events: int


@dataclass(frozen=True)
class CleansingStatistics:
    """Summarize the complete cleansing execution."""

    row_count: int
    column_count: int
    rules_configured: int
    rules_executed: int
    cells_evaluated: int
    null_cells_skipped: int
    empty_cells_skipped: int
    change_events: int
    changed_cells: int
    changed_records: int
    unchanged_records: int


@dataclass
class CleansingResult:
    """Contain the cleansed dataset and execution audit."""

    dataframe: pd.DataFrame
    config_name: str
    statistics: CleansingStatistics
    rule_statistics: tuple[RuleStatistics, ...]
    changes: tuple[ChangeRecord, ...]
