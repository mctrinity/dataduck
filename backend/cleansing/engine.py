"""Non-destructive execution of configured cleansing rules."""

import pandas as pd

from backend.cleansing.config import validate_config
from backend.cleansing.exceptions import (
    InvalidDatasetError,
    TransformationError,
)
from backend.cleansing.models import (
    ChangeRecord,
    CleansingConfig,
    CleansingResult,
    CleansingStatistics,
    RuleStatistics,
)
from backend.cleansing.registry import prepare_transformation


def validate_dataset(dataframe: pd.DataFrame) -> None:
    """Validate the structure and values of an input dataset."""
    if not isinstance(dataframe, pd.DataFrame):
        raise InvalidDatasetError("Expected a pandas DataFrame.")

    row_count, column_count = dataframe.shape

    if row_count == 0 or column_count == 0:
        raise InvalidDatasetError("Dataset must contain rows and columns.")

    if not dataframe.columns.is_unique:
        raise InvalidDatasetError("Dataset contains duplicate column names.")

    for column in dataframe.columns:
        if not isinstance(column, str):
            raise InvalidDatasetError("Column names must be strings.")

        if not column.strip():
            raise InvalidDatasetError("Column names must not be blank.")

        populated = dataframe[column].dropna()

        if not all(isinstance(value, str) for value in populated):
            raise InvalidDatasetError(f"Column {column!r} contains non-string values.")


def cleanse(
    dataframe: pd.DataFrame,
    config: CleansingConfig,
) -> CleansingResult:
    """Execute cleansing rules without modifying the source dataset."""
    validate_dataset(dataframe)

    validated = validate_config(
        config,
        columns=tuple(dataframe.columns),
    )

    prepared = tuple(prepare_transformation(rule) for rule in validated.rules)

    result = dataframe.copy(deep=True)

    row_count, column_count = result.shape

    changes: list[ChangeRecord] = []
    rule_statistics: list[RuleStatistics] = []

    changed_cells: set[tuple[int, str]] = set()
    changed_records: set[int] = set()

    total_evaluated = 0
    total_null_skipped = 0
    total_empty_skipped = 0

    for rule_index, (rule, transform) in enumerate(
        zip(validated.rules, prepared, strict=True)
    ):
        column_position = int(result.columns.get_loc(rule.column))

        cells_evaluated = 0
        null_cells_skipped = 0
        empty_cells_skipped = 0
        change_events = 0

        for row_position in range(row_count):
            original = result.iat[row_position, column_position]

            cells_evaluated += 1

            if pd.isna(original):
                null_cells_skipped += 1
                continue

            if original == "":
                empty_cells_skipped += 1
                continue

            try:
                transformed = transform(original)

                if not isinstance(transformed, str):
                    raise TypeError("Transformation must return a string.")

                if transformed == original:
                    continue

                result.iat[row_position, column_position] = transformed

            except Exception as exc:
                raise TransformationError(
                    f"Rule {rule_index} ({rule.operation!r}) "
                    f"failed at row {row_position}, "
                    f"column {rule.column!r}."
                ) from exc

            changes.append(
                ChangeRecord(
                    rule_index=rule_index,
                    row_position=row_position,
                    column=rule.column,
                    operation=rule.operation,
                    original_value=original,
                    cleansed_value=transformed,
                )
            )

            changed_cells.add((row_position, rule.column))

            changed_records.add(row_position)
            change_events += 1

        rule_statistics.append(
            RuleStatistics(
                rule_index=rule_index,
                column=rule.column,
                operation=rule.operation,
                cells_evaluated=cells_evaluated,
                null_cells_skipped=null_cells_skipped,
                empty_cells_skipped=empty_cells_skipped,
                change_events=change_events,
            )
        )

        total_evaluated += cells_evaluated
        total_null_skipped += null_cells_skipped
        total_empty_skipped += empty_cells_skipped

    statistics = CleansingStatistics(
        row_count=row_count,
        column_count=column_count,
        rules_configured=len(validated.rules),
        rules_executed=len(rule_statistics),
        cells_evaluated=total_evaluated,
        null_cells_skipped=total_null_skipped,
        empty_cells_skipped=total_empty_skipped,
        change_events=len(changes),
        changed_cells=len(changed_cells),
        changed_records=len(changed_records),
        unchanged_records=row_count - len(changed_records),
    )

    return CleansingResult(
        dataframe=result,
        config_name=validated.name,
        statistics=statistics,
        rule_statistics=tuple(rule_statistics),
        changes=tuple(changes),
    )
