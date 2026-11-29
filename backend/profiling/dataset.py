"""Dataset-level profiling statistics."""

import pandas as pd

from backend.profiling.exceptions import InvalidDatasetError
from backend.profiling.models import DatasetProfile
from backend.profiling.utils import missing_mask, percentage


def profile_dataset(dataframe: pd.DataFrame) -> DatasetProfile:
    """Calculate dataset-level statistics without modifying data."""
    if not isinstance(dataframe, pd.DataFrame):
        raise InvalidDatasetError("Expected a pandas DataFrame.")

    row_count, column_count = dataframe.shape

    if row_count == 0 or column_count == 0:
        raise InvalidDatasetError("Dataset must contain rows and columns.")

    if not dataframe.columns.is_unique:
        raise InvalidDatasetError("Dataset contains duplicate column names.")

    total_cells = row_count * column_count
    missing_cells = 0

    for column in dataframe.columns:
        if not isinstance(column, str):
            raise InvalidDatasetError("Column names must be strings.")

        if not column.strip():
            raise InvalidDatasetError("Column names must not be blank.")

        series = dataframe[column]
        populated = series.dropna()

        if not all(isinstance(value, str) for value in populated):
            raise InvalidDatasetError(f"Column {column!r} contains non-string values.")

        missing_cells += int(missing_mask(series.astype("string")).sum())

    populated_cells = total_cells - missing_cells
    duplicate_count = int(dataframe.duplicated().sum())

    return DatasetProfile(
        row_count=row_count,
        column_count=column_count,
        total_cells=total_cells,
        missing_cells=missing_cells,
        populated_cells=populated_cells,
        completeness_percentage=percentage(populated_cells, total_cells),
        duplicate_count=duplicate_count,
        unique_record_count=row_count - duplicate_count,
        memory_usage_bytes=int(dataframe.memory_usage(index=True, deep=True).sum()),
    )
