"""Shared utilities for dataset profiling."""

import pandas as pd


def missing_mask(series: pd.Series) -> pd.Series:
    """Identify null, empty, and whitespace-only values."""
    return series.isna() | series.str.strip().eq("").fillna(False)


def percentage(count: int, total: int) -> float:
    """Calculate a percentage safely."""
    if total == 0:
        return 0.0

    return round(count / total * 100, 2)
