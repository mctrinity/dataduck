"""Execution engine for configurable dataset validation."""

from collections import Counter

import pandas as pd

from backend.validation.config import validate_config
from backend.validation.exceptions import (
    InvalidDatasetError,
    ValidationExecutionError,
)
from backend.validation.models import (
    RuleStatistics,
    ValidationConfig,
    ValidationResult,
    ValidationStatistics,
    ValidationViolation,
)
from backend.validation.registry import prepare_validator
from backend.validation.validators import is_missing

VIOLATION_MESSAGES = {
    "required": "Required value is missing.",
    "data_type": "Value does not match the expected data type.",
    "email": "Value is not a valid email address.",
    "regex": "Value does not match the configured pattern.",
    "numeric_range": "Value is outside the permitted numeric range.",
    "date_format": "Value does not match the expected date format.",
    "allowed_values": "Value is not in the permitted collection.",
    "unique": "Value is not unique.",
    "length": "Value is outside the permitted length boundaries.",
}


def _validate_dataset(dataframe: pd.DataFrame) -> None:
    """Validate the structure and supported values of a dataset."""
    if not isinstance(dataframe, pd.DataFrame):
        raise InvalidDatasetError("Expected a pandas DataFrame.")

    if dataframe.empty:
        raise InvalidDatasetError("Dataset must not be empty.")

    if not dataframe.columns.is_unique:
        raise InvalidDatasetError("Dataset columns must be unique.")

    for column in dataframe.columns:
        if not isinstance(column, str) or not column.strip():
            raise InvalidDatasetError("Dataset column names must be non-empty strings.")

    for column in dataframe.columns:
        for row_position, value in enumerate(dataframe[column]):
            if isinstance(value, str):
                continue

            if pd.api.types.is_scalar(value) and pd.isna(value):
                continue

            raise InvalidDatasetError(
                f"Unsupported value in column {column!r}, "
                f"row position {row_position}. "
                "Expected a string or null value."
            )


def _normalize_value(value: object) -> str | None:
    """Represent null values consistently without changing strings."""
    if isinstance(value, str):
        return value

    return None


def validate(
    dataframe: pd.DataFrame,
    config: ValidationConfig,
) -> ValidationResult:
    """Validate a dataset without modifying its original values."""
    _validate_dataset(dataframe)

    validated_config = validate_config(
        config,
        columns=list(dataframe.columns),
    )

    violations: list[ValidationViolation] = []
    rule_statistics: list[RuleStatistics] = []

    invalid_cells: set[tuple[int, str]] = set()
    invalid_records: set[int] = set()

    row_count, column_count = dataframe.shape

    for rule_index, rule in enumerate(validated_config.rules):
        values = [_normalize_value(value) for value in dataframe[rule.column]]

        if rule.rule == "unique":
            value_counts = Counter(
                value for value in values if value is not None and not is_missing(value)
            )

            validator = prepare_validator(
                rule,
                value_counts=value_counts,
            )
        else:
            validator = prepare_validator(rule)

        cells_evaluated = 0
        cells_skipped = 0
        cells_passed = 0
        cells_failed = 0

        for row_position, value in enumerate(values):
            if rule.rule != "required" and is_missing(value):
                cells_skipped += 1
                continue

            cells_evaluated += 1

            try:
                passed = validator(value)
            except Exception as exc:
                raise ValidationExecutionError(
                    f"Unable to execute rule {rule.rule!r} "
                    f"on column {rule.column!r}, "
                    f"row position {row_position}."
                ) from exc

            if passed:
                cells_passed += 1
                continue

            cells_failed += 1

            violations.append(
                ValidationViolation(
                    rule_index=rule_index,
                    row_position=row_position,
                    column=rule.column,
                    rule=rule.rule,
                    value=value,
                    message=VIOLATION_MESSAGES[rule.rule],
                )
            )

            invalid_cells.add((row_position, rule.column))
            invalid_records.add(row_position)

        rule_statistics.append(
            RuleStatistics(
                rule_index=rule_index,
                column=rule.column,
                rule=rule.rule,
                cells_evaluated=cells_evaluated,
                cells_skipped=cells_skipped,
                cells_passed=cells_passed,
                cells_failed=cells_failed,
            )
        )

    statistics = ValidationStatistics(
        row_count=row_count,
        column_count=column_count,
        rules_configured=len(validated_config.rules),
        rules_executed=len(rule_statistics),
        cells_evaluated=sum(item.cells_evaluated for item in rule_statistics),
        cells_skipped=sum(item.cells_skipped for item in rule_statistics),
        cells_passed=sum(item.cells_passed for item in rule_statistics),
        cells_failed=sum(item.cells_failed for item in rule_statistics),
        total_violations=len(violations),
        invalid_cells=len(invalid_cells),
        invalid_records=len(invalid_records),
        valid_records=row_count - len(invalid_records),
    )

    return ValidationResult(
        config_name=validated_config.name,
        statistics=statistics,
        rule_statistics=tuple(rule_statistics),
        violations=tuple(violations),
    )
