"""Character pattern and capitalization analysis."""

from collections import Counter

import pandas as pd

from backend.profiling.exceptions import ProfilingConfigurationError
from backend.profiling.models import ValueFrequency
from backend.profiling.utils import missing_mask, percentage


def character_pattern(value: str) -> str:
    """Represent a value using character classification symbols."""
    pattern = []

    for char in value:
        if char.isupper():
            pattern.append("A")
        elif char.islower():
            pattern.append("a")
        elif char.isdecimal():
            pattern.append("9")
        elif char.isalpha():
            pattern.append("L")
        elif char.isspace():
            pattern.append(" ")
        else:
            pattern.append(char)

    return "".join(pattern)


def classify_capitalization(value: str) -> str:
    """Classify capitalization without modifying the value."""
    if value.isupper():
        return "uppercase"

    if value.islower():
        return "lowercase"

    if value.istitle():
        return "title_case"

    if not any(char.isupper() or char.islower() for char in value):
        return "uncased"

    return "mixed_case"


def profile_patterns(
    series: pd.Series,
    top_n: int = 10,
) -> tuple[ValueFrequency, ...]:
    """Return the most frequent populated character patterns."""
    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n < 0:
        raise ProfilingConfigurationError("top_n must be a non-negative integer.")

    values = series.astype("string")
    populated = values[~missing_mask(values)]

    counts = Counter(character_pattern(value) for value in populated)

    ranked = sorted(
        counts.items(),
        key=lambda item: (-item[1], item[0]),
    )

    return tuple(
        ValueFrequency(
            value=pattern,
            count=count,
            percentage=percentage(count, len(populated)),
        )
        for pattern, count in ranked[:top_n]
    )


def profile_capitalization(
    series: pd.Series,
) -> tuple[ValueFrequency, ...]:
    """Return capitalization distribution for populated values."""
    values = series.astype("string")
    populated = values[~missing_mask(values)]

    counts = Counter(classify_capitalization(value) for value in populated)

    return tuple(
        ValueFrequency(
            value=category,
            count=count,
            percentage=percentage(count, len(populated)),
        )
        for category, count in sorted(counts.items())
    )
