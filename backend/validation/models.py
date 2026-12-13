"""Data models for validation configuration and results."""

from dataclasses import dataclass, field

type ParameterValue = str | int | float | bool | list[str]


@dataclass(frozen=True)
class ValidationRule:
    """Define a validation rule for a specific column."""

    column: str
    rule: str
    parameters: dict[str, ParameterValue] = field(default_factory=dict)


@dataclass(frozen=True)
class ValidationConfig:
    """Define an ordered collection of validation rules."""

    name: str
    rules: tuple[ValidationRule, ...]


@dataclass(frozen=True)
class ValidationViolation:
    """Record an individual validation failure."""

    rule_index: int
    row_position: int
    column: str
    rule: str
    value: str | None
    message: str


@dataclass(frozen=True)
class RuleStatistics:
    """Summarize the execution of an individual rule."""

    rule_index: int
    column: str
    rule: str
    cells_evaluated: int
    cells_skipped: int
    cells_passed: int
    cells_failed: int


@dataclass(frozen=True)
class ValidationStatistics:
    """Summarize the complete validation execution."""

    row_count: int
    column_count: int
    rules_configured: int
    rules_executed: int
    cells_evaluated: int
    cells_skipped: int
    cells_passed: int
    cells_failed: int
    total_violations: int
    invalid_cells: int
    invalid_records: int
    valid_records: int

    @property
    def validity_percentage(self) -> float:
        """Return the percentage of records without violations."""
        if self.row_count == 0:
            return 0.0

        return round(self.valid_records / self.row_count * 100, 2)


@dataclass(frozen=True)
class ValidationResult:
    """Contain the complete dataset validation report."""

    config_name: str
    statistics: ValidationStatistics
    rule_statistics: tuple[RuleStatistics, ...]
    violations: tuple[ValidationViolation, ...]

    @property
    def is_valid(self) -> bool:
        """Return whether the dataset has no validation violations."""
        return self.statistics.total_violations == 0
