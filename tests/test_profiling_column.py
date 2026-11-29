"""Tests for column-level profiling."""

from dataclasses import FrozenInstanceError

import pandas as pd
import pytest

from backend.profiling.column import profile_column
from backend.profiling.exceptions import (
    InvalidDatasetError,
    ProfilingConfigurationError,
)


def test_column_identity():
    series = pd.Series(["Alice", "Bob"], name="first_name")
    result = profile_column(series)

    assert result.name == "first_name"
    assert result.total_count == 2
    assert result.populated_count == 2


def test_missing_values():
    series = pd.Series(
        ["Alice", "", " ", None, pd.NA],
        name="value",
    )

    result = profile_column(series)

    assert result.total_count == 5
    assert result.missing_count == 4
    assert result.populated_count == 1
    assert result.completeness_percentage == 20.0


def test_literal_null_values():
    series = pd.Series(
        ["NULL", "NA", "NaN", "None"],
        name="value",
    )

    result = profile_column(series)

    assert result.missing_count == 0
    assert result.populated_count == 4
    assert result.completeness_percentage == 100.0


def test_distinct_and_unique_counts():
    series = pd.Series(
        ["Alice", "Alice", "Bob", "Charlie", ""],
        name="value",
    )

    result = profile_column(series)

    assert result.distinct_count == 3
    assert result.unique_count == 2


def test_case_sensitive_frequencies():
    series = pd.Series(
        ["Alice", "ALICE", "alice"],
        name="value",
    )

    result = profile_column(series)

    assert result.distinct_count == 3
    assert result.unique_count == 3


def test_whitespace_sensitive_frequencies():
    series = pd.Series(
        ["Alice", " Alice", "Alice "],
        name="value",
    )

    result = profile_column(series)

    assert result.distinct_count == 3
    assert result.unique_count == 3


def test_length_statistics():
    series = pd.Series(
        ["A", "ABC", "ABCDE", "", None],
        name="value",
    )

    result = profile_column(series)

    assert result.min_length == 1
    assert result.max_length == 5
    assert result.average_length == 3.0


def test_length_preserves_whitespace():
    series = pd.Series(
        [" A ", "ABC"],
        name="value",
    )

    result = profile_column(series)

    assert result.min_length == 3
    assert result.max_length == 3
    assert result.average_length == 3.0


def test_whitespace_count():
    series = pd.Series(
        [" Alice", "Bob ", " Charlie ", "New York", "", " ", None],
        name="value",
    )

    result = profile_column(series)

    assert result.whitespace_count == 4


def test_internal_whitespace_not_flagged():
    series = pd.Series(
        ["New York", "United Kingdom"],
        name="value",
    )

    result = profile_column(series)

    assert result.whitespace_count == 0


def test_frequency_ordering():
    series = pd.Series(
        ["Bob", "Alice", "Bob", "Charlie", "Alice", "Bob"],
        name="value",
    )

    result = profile_column(series)

    assert [item.value for item in result.top_values] == [
        "Bob",
        "Alice",
        "Charlie",
    ]

    assert [item.count for item in result.top_values] == [
        3,
        2,
        1,
    ]


def test_frequency_tie_ordering():
    series = pd.Series(
        ["Charlie", "Bob", "Alice"],
        name="value",
    )

    result = profile_column(series)

    assert [item.value for item in result.top_values] == [
        "Alice",
        "Bob",
        "Charlie",
    ]


def test_frequency_percentage_excludes_missing():
    series = pd.Series(
        ["Alice", "Alice", "Bob", ""],
        name="value",
    )

    result = profile_column(series)

    assert result.top_values[0].percentage == 66.67
    assert result.top_values[1].percentage == 33.33


def test_top_n_limit():
    series = pd.Series(
        ["Alice", "Bob", "Charlie"],
        name="value",
    )

    result = profile_column(series, top_n=2)

    assert len(result.top_values) == 2
    assert len(result.top_patterns) == 2


def test_top_n_zero():
    series = pd.Series(
        ["Alice", "Bob"],
        name="value",
    )

    result = profile_column(series, top_n=0)

    assert result.top_values == ()
    assert result.top_patterns == ()
    assert result.capitalization_distribution


def test_all_missing_column():
    series = pd.Series(
        ["", " ", None],
        name="value",
    )

    result = profile_column(series)

    assert result.inferred_type == "empty"
    assert result.missing_count == 3
    assert result.populated_count == 0
    assert result.completeness_percentage == 0.0
    assert result.distinct_count == 0
    assert result.unique_count == 0
    assert result.min_length is None
    assert result.max_length is None
    assert result.average_length is None
    assert result.top_values == ()
    assert result.top_patterns == ()
    assert result.capitalization_distribution == ()


def test_empty_series():
    series = pd.Series(
        [],
        dtype="string",
        name="value",
    )

    result = profile_column(series)

    assert result.total_count == 0
    assert result.inferred_type == "empty"
    assert result.completeness_percentage == 0.0


def test_type_inference_integration():
    series = pd.Series(
        ["123", "456", ""],
        name="value",
    )

    result = profile_column(series)

    assert result.inferred_type == "integer"


def test_pattern_integration():
    series = pd.Series(
        ["AB123", "CD456", "INVALID"],
        name="value",
    )

    result = profile_column(series)

    assert result.top_patterns[0].value == "AA999"
    assert result.top_patterns[0].count == 2
    assert result.top_patterns[0].percentage == 66.67


def test_capitalization_integration():
    series = pd.Series(
        ["Alice", "ALICE", "alice", "123", ""],
        name="value",
    )

    result = profile_column(series)

    counts = {item.value: item.count for item in result.capitalization_distribution}

    assert counts == {
        "title_case": 1,
        "uppercase": 1,
        "lowercase": 1,
        "uncased": 1,
    }


def test_source_series_unchanged():
    series = pd.Series(
        [" Alice ", "BOB", "", None],
        name="value",
    )

    original = series.copy(deep=True)

    profile_column(series)

    pd.testing.assert_series_equal(series, original)


def test_profile_is_immutable():
    series = pd.Series(["Alice"], name="value")
    result = profile_column(series)

    with pytest.raises(FrozenInstanceError):
        result.total_count = 99


@pytest.mark.parametrize(
    "invalid",
    [None, [], {}, "Alice", pd.DataFrame()],
)
def test_invalid_series_type(invalid):
    with pytest.raises(InvalidDatasetError):
        profile_column(invalid)


@pytest.mark.parametrize("name", [None, 123, True])
def test_invalid_column_name(name):
    series = pd.Series(["Alice"], name=name)

    with pytest.raises(InvalidDatasetError):
        profile_column(series)


@pytest.mark.parametrize("value", [123, 1.5, True])
def test_non_string_values(value):
    series = pd.Series(
        ["Alice", value],
        dtype=object,
        name="value",
    )

    with pytest.raises(InvalidDatasetError):
        profile_column(series)


@pytest.mark.parametrize(
    "top_n",
    [-1, True, 1.5, "10", None],
)
def test_invalid_top_n(top_n):
    series = pd.Series(["Alice"], name="value")

    with pytest.raises(ProfilingConfigurationError):
        profile_column(series, top_n=top_n)


def test_all_null_string_dtype_column():
    series = pd.Series(
        [pd.NA, pd.NA],
        dtype="string",
        name="value",
    )

    result = profile_column(series)

    assert result.missing_count == 2
    assert result.populated_count == 0
    assert result.inferred_type == "empty"
    assert result.top_values == ()
    assert result.top_patterns == ()
    assert result.capitalization_distribution == ()


@pytest.mark.parametrize("name", ["", " ", "\t"])
def test_blank_column_name(name):
    series = pd.Series(["Alice"], name=name)

    with pytest.raises(InvalidDatasetError):
        profile_column(series)


def test_tuple_column_name():
    series = pd.Series(
        ["Alice"],
        name=("group", "name"),
    )

    with pytest.raises(InvalidDatasetError):
        profile_column(series)


@pytest.mark.parametrize("name", ["Pr\u00e9nom", " name "])
def test_valid_column_name_preserved(name):
    series = pd.Series(["Alice"], name=name)

    result = profile_column(series)

    assert result.name == name
    assert series.name == name
