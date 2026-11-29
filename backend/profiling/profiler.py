"""Unified dataset profiling engine."""

import pandas as pd

from backend.profiling.column import profile_column
from backend.profiling.dataset import profile_dataset
from backend.profiling.exceptions import ProfilingConfigurationError
from backend.profiling.models import ProfileResult


def profile(
    dataframe: pd.DataFrame,
    top_n: int = 10,
) -> ProfileResult:
    """Generate a complete profile without modifying source data."""
    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n < 0:
        raise ProfilingConfigurationError("top_n must be a non-negative integer.")

    dataset_profile = profile_dataset(dataframe)

    column_profiles = tuple(
        profile_column(dataframe[column], top_n=top_n) for column in dataframe.columns
    )

    return ProfileResult(
        dataset=dataset_profile,
        columns=column_profiles,
    )
