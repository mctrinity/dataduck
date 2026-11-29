"""Column-level profiling statistics."""

import pandas as pd

from backend.profiling.exceptions import (
    InvalidDatasetError,
    ProfilingConfigurationError,
)
from backend.profiling.inference import infer_data_type
from backend.profiling.models import ColumnProfile, ValueFrequency
from backend.profiling.patterns import profile_capitalization, profile_patterns
from backend.profiling.utils import missing_mask, percentage


def profile_column(
    series: pd.Series,
    top_n: int = 10,
) -> ColumnProfile:
    """Calculate statistics for an individual column."""
    if not isinstance(series, pd.Series):
        raise InvalidDatasetError("Expected a pandas Series.")

    if not isinstance(series.name, str):
        raise InvalidDatasetError("Column name must be a string.")

    if not series.name.strip():
        raise InvalidDatasetError("Column name must not be blank.")

    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n < 0:
        raise ProfilingConfigurationError("top_n must be a non-negative integer.")

    non_null = series.dropna()

    if not all(isinstance(value, str) for value in non_null):
        raise InvalidDatasetError(f"Column {series.name!r} contains non-string values.")

    values = series.astype("string")
    missing = missing_mask(values)
    populated = values[~missing]

    total_count = len(values)
    missing_count = int(missing.sum())
    populated_count = len(populated)

    frequencies = populated.value_counts()

    ranked_values = sorted(
        frequencies.items(),
        key=lambda item: (-int(item[1]), item[0]),
    )

    top_values = tuple(
        ValueFrequency(
            value=str(value),
            count=int(count),
            percentage=percentage(int(count), populated_count),
        )
        for value, count in ranked_values[:top_n]
    )

    lengths = populated.str.len()

    whitespace_count = int(values.ne(values.str.strip()).fillna(False).sum())

    return ColumnProfile(
        name=series.name,
        inferred_type=infer_data_type(values),
        total_count=total_count,
        missing_count=missing_count,
        populated_count=populated_count,
        completeness_percentage=percentage(populated_count, total_count),
        distinct_count=len(frequencies),
        unique_count=int(frequencies.eq(1).sum()),
        min_length=int(lengths.min()) if populated_count else None,
        max_length=int(lengths.max()) if populated_count else None,
        average_length=(round(float(lengths.mean()), 2) if populated_count else None),
        whitespace_count=whitespace_count,
        top_values=top_values,
        top_patterns=profile_patterns(values, top_n=top_n),
        capitalization_distribution=profile_capitalization(values),
    )
