"""Tests for conservative data type inference."""

import pandas as pd
import pytest

from backend.profiling.inference import (
    classify_value,
    infer_data_type,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", "empty"),
        ("   ", "empty"),
        ("123", "integer"),
        ("0", "integer"),
        ("-123", "integer"),
        ("+123", "integer"),
        ("12.50", "decimal"),
        ("-12.50", "decimal"),
        ("+12.50", "decimal"),
        ("0.00", "decimal"),
        ("true", "boolean"),
        ("FALSE", "boolean"),
        ("True", "boolean"),
        ("2026-11-30", "date"),
        ("2024-02-29", "date"),
        ("2026-02-29", "text"),
        ("2026-02-30", "text"),
        ("2026-13-01", "text"),
        ("2026-1-1", "text"),
        ("00123", "text"),
        ("000", "text"),
        ("01.50", "text"),
        ("07700 900001", "text"),
        ("SW1A 1AA", "text"),
        ("DD000001", "text"),
        ("1e10", "text"),
        ("1,000", "text"),
        ("12,50", "text"),
        ("12.50 GBP", "text"),
        ("2026-11-30T00:00:00Z", "text"),
        ("NULL", "text"),
        ("NA", "text"),
        ("NaN", "text"),
        ("None", "text"),
        (" 123 ", "integer"),
        (" true ", "boolean"),
        ("London", "text"),
        ("bugger", "text"),
    ],
)
def test_classify_value(value, expected):
    assert classify_value(value) == expected


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([], "empty"),
        (["", " ", None, pd.NA], "empty"),
        (["123", "456", "-789"], "integer"),
        (["123", "", None], "integer"),
        (["12.50", "3.14"], "decimal"),
        (["123", "45.67"], "decimal"),
        (["true", "FALSE", "True"], "boolean"),
        (["2026-11-30", "2025-01-01"], "date"),
        (["London", "York", "Leeds"], "text"),
        (["00123", "00456"], "text"),
        (["NULL", "NA", "NaN", "None"], "text"),
        (["123", "London"], "mixed"),
        (["true", "123"], "mixed"),
        (["2026-11-30", "INVALID"], "mixed"),
        (["00123", "456"], "mixed"),
        (["true", "false", ""], "boolean"),
        ([" 123 ", "456"], "integer"),
        (["123", "123", "123"], "integer"),
    ],
)
def test_infer_data_type(values, expected):
    series = pd.Series(
        values,
        dtype="string",
        name="value",
    )

    assert infer_data_type(series) == expected


def test_source_series_unchanged():
    series = pd.Series(
        ["00123", " 456 ", "", pd.NA],
        dtype="string",
        name="value",
    )

    original = series.copy(deep=True)

    infer_data_type(series)

    pd.testing.assert_series_equal(series, original)
