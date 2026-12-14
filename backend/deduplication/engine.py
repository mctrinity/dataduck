"""Core execution engine for exact record deduplication."""

import pandas as pd
from pandas.api.types import is_scalar

from backend.deduplication.config import validate_config
from backend.deduplication.exceptions import (
    DeduplicationExecutionError,
    InvalidDatasetError,
)
from backend.deduplication.models import (
    DeduplicationAudit,
    DeduplicationConfig,
    DeduplicationResult,
    DeduplicationStatistics,
    DuplicateGroup,
)
from backend.deduplication.registry import get_strategy

type MatchingKey = tuple[str | None, ...]


def _validate_dataset(dataframe: pd.DataFrame) -> None:
    """Validate the input dataset."""

    if not isinstance(dataframe, pd.DataFrame):
        raise InvalidDatasetError("Expected a pandas DataFrame.")

    if dataframe.empty:
        raise InvalidDatasetError("Dataset must not be empty.")

    if not dataframe.columns.is_unique:
        raise InvalidDatasetError("Dataset column names must be unique.")

    for column in dataframe.columns:
        if not isinstance(column, str) or not column.strip():
            raise InvalidDatasetError("Dataset column names must be non-empty strings.")

    for row in dataframe.itertuples(index=False, name=None):
        for value in row:
            if isinstance(value, str):
                continue

            if is_scalar(value) and pd.isna(value):
                continue

            raise InvalidDatasetError(
                "Dataset values must be strings or missing values."
            )


def _normalize_value(value: object) -> str | None:
    """Normalize null values without modifying populated strings."""

    if isinstance(value, str):
        return value

    return None


def _is_missing(value: str | None) -> bool:
    """Identify missing matching values."""

    return value is None or not value.strip()


def _build_matching_groups(
    dataframe: pd.DataFrame,
    matching_columns: tuple[str, ...],
    skip_missing: bool,
) -> dict[MatchingKey, list[int]]:
    """Group original row positions by exact matching values."""

    groups: dict[MatchingKey, list[int]] = {}

    matching_data = dataframe.loc[:, list(matching_columns)]

    for position, row in enumerate(matching_data.itertuples(index=False, name=None)):
        key = tuple(_normalize_value(value) for value in row)

        if skip_missing and any(_is_missing(value) for value in key):
            continue

        groups.setdefault(key, []).append(position)

    return groups


def deduplicate(
    dataframe: pd.DataFrame,
    config: DeduplicationConfig,
) -> DeduplicationResult:
    """Return a deduplicated dataset without modifying the input."""

    _validate_dataset(dataframe)

    config = validate_config(
        config,
        columns=list(dataframe.columns),
    )

    matching_columns = (
        tuple(dataframe.columns)
        if config.matching_columns is None
        else config.matching_columns
    )

    skip_missing = config.matching_columns is not None

    strategy = get_strategy(config.strategy)

    matching_groups = _build_matching_groups(
        dataframe,
        matching_columns,
        skip_missing,
    )

    duplicate_groups: list[DuplicateGroup] = []
    audit: list[DeduplicationAudit] = []
    removed_positions: set[int] = set()

    for matching_values, positions in matching_groups.items():
        if len(positions) < 2:
            continue

        row_positions = tuple(positions)
        group_id = len(duplicate_groups)

        try:
            survivor_position = strategy(row_positions)
        except Exception as exc:
            raise DeduplicationExecutionError(
                f"Survivor selection failed for group {group_id}."
            ) from exc

        if survivor_position not in row_positions:
            raise DeduplicationExecutionError(
                f"Invalid survivor position for group {group_id}."
            )

        group_removed = tuple(
            position for position in row_positions if position != survivor_position
        )

        duplicate_groups.append(
            DuplicateGroup(
                group_id=group_id,
                matching_values=matching_values,
                row_positions=row_positions,
                survivor_position=survivor_position,
                removed_positions=group_removed,
            )
        )

        for position in group_removed:
            removed_positions.add(position)

            audit.append(
                DeduplicationAudit(
                    group_id=group_id,
                    removed_position=position,
                    survivor_position=survivor_position,
                    matching_values=matching_values,
                    strategy=config.strategy,
                )
            )

    retained_positions = [
        position
        for position in range(len(dataframe))
        if position not in removed_positions
    ]

    result_dataframe = dataframe.iloc[retained_positions].copy(deep=True)

    duplicate_records = sum(len(group.row_positions) for group in duplicate_groups)

    statistics = DeduplicationStatistics(
        original_records=len(dataframe),
        retained_records=len(result_dataframe),
        removed_records=len(removed_positions),
        column_count=len(dataframe.columns),
        duplicate_groups=len(duplicate_groups),
        duplicate_records=duplicate_records,
        unique_records=len(dataframe) - duplicate_records,
    )

    return DeduplicationResult(
        dataframe=result_dataframe,
        config_name=config.name,
        matching_columns=matching_columns,
        strategy=config.strategy,
        statistics=statistics,
        groups=tuple(duplicate_groups),
        audit=tuple(audit),
    )
