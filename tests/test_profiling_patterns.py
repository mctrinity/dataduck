"""Tests for character patterns and capitalization analysis."""

import pandas as pd
import pytest

from backend.profiling.exceptions import ProfilingConfigurationError
from backend.profiling.patterns import (
    character_pattern,
    classify_capitalization,
    profile_capitalization,
    profile_patterns,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", ""),
        ("ABC", "AAA"),
        ("abc", "aaa"),
        ("123", "999"),
        ("Michael", "Aaaaaaa"),
        ("mIcHaEl", "aAaAaAa"),
        ("SW1A 1AA", "AA9A 9AA"),
        ("INVALID", "AAAAAAA"),
        ("07700 900001", "99999 999999"),
        ("DD000001", "AA999999"),
        ("2026-11-30", "9999-99-99"),
        ("abc@example.com", "aaa@aaaaaaa.aaa"),
        ("123ABC", "999AAA"),
        ("  Bob  ", "  Aaa  "),
        ("A\tB", "A A"),
        ("A\nB", "A A"),
        ("A-B", "A-A"),
        ("12.50", "99.99"),
        ("bugger", "aaaaaa"),
        ("\u00c9lodie", "Aaaaaa"),
        ("\u00f1", "a"),
        ("\u4e2d\u6587", "LL"),
        ("\u0661\u0662\u0663", "999"),
        ("A_B", "A_A"),
        ("+44", "+99"),
    ],
)
def test_character_pattern(value, expected):
    assert character_pattern(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", "uncased"),
        ("   ", "uncased"),
        ("MICHAEL", "uppercase"),
        ("michael", "lowercase"),
        ("Michael", "title_case"),
        ("mIcHaEl", "mixed_case"),
        ("123456", "uncased"),
        ("SW1A 1AA", "uppercase"),
        ("07700 900001", "uncased"),
        ("DD000001", "uppercase"),
        ("New York", "title_case"),
        ("NEW YORK", "uppercase"),
        ("new york", "lowercase"),
        ("McDonald", "mixed_case"),
        ("A", "uppercase"),
        ("a", "lowercase"),
        ("!@#$", "uncased"),
        ("\u00c9lodie", "title_case"),
        ("\u4e2d\u6587", "uncased"),
        ("bugger", "lowercase"),
    ],
)
def test_classify_capitalization(value, expected):
    assert classify_capitalization(value) == expected


def test_pattern_frequency():
    series = pd.Series(
        ["AB123", "CD456", "INVALID"],
        dtype="string",
    )

    result = profile_patterns(series)

    assert result[0].value == "AA999"
    assert result[0].count == 2
    assert result[0].percentage == 66.67
    assert result[1].value == "AAAAAAA"
    assert result[1].count == 1


def test_pattern_tie_ordering():
    series = pd.Series(
        ["123", "ABC", "abc"],
        dtype="string",
    )

    result = profile_patterns(series)

    assert [item.value for item in result] == [
        "999",
        "AAA",
        "aaa",
    ]


def test_pattern_missing_values_excluded():
    series = pd.Series(
        ["ABC", "DEF", "", " ", pd.NA],
        dtype="string",
    )

    result = profile_patterns(series)

    assert len(result) == 1
    assert result[0].count == 2
    assert result[0].percentage == 100.0


def test_pattern_top_n():
    series = pd.Series(
        ["ABC", "abc", "123"],
        dtype="string",
    )

    assert len(profile_patterns(series, top_n=2)) == 2


def test_pattern_top_n_zero():
    series = pd.Series(["ABC"], dtype="string")

    assert profile_patterns(series, top_n=0) == ()


@pytest.mark.parametrize(
    "top_n",
    [-1, True, 1.5, "10", None],
)
def test_invalid_top_n(top_n):
    series = pd.Series(["ABC"], dtype="string")

    with pytest.raises(ProfilingConfigurationError):
        profile_patterns(series, top_n=top_n)


def test_capitalization_distribution():
    series = pd.Series(
        ["Alice", "Bob", "ALICE", "alice", "123", "aLiCe"],
        dtype="string",
    )

    result = profile_capitalization(series)

    counts = {item.value: item.count for item in result}

    assert counts == {
        "title_case": 2,
        "uppercase": 1,
        "lowercase": 1,
        "uncased": 1,
        "mixed_case": 1,
    }


def test_capitalization_percentage():
    series = pd.Series(
        ["Alice", "Bob", "ALICE", ""],
        dtype="string",
    )

    result = profile_capitalization(series)

    percentages = {item.value: item.percentage for item in result}

    assert percentages["title_case"] == 66.67
    assert percentages["uppercase"] == 33.33


def test_capitalization_missing_values_excluded():
    series = pd.Series(
        ["ABC", "", " ", pd.NA],
        dtype="string",
    )

    result = profile_capitalization(series)

    assert len(result) == 1
    assert result[0].value == "uppercase"
    assert result[0].count == 1
    assert result[0].percentage == 100.0


@pytest.mark.parametrize(
    "values",
    [[], ["", " ", pd.NA], [pd.NA, pd.NA]],
)
def test_empty_and_missing_series(values):
    series = pd.Series(values, dtype="string")

    assert profile_patterns(series) == ()
    assert profile_capitalization(series) == ()


def test_source_series_unchanged():
    series = pd.Series(
        [" Alice ", "ABC", "123", "", pd.NA],
        dtype="string",
    )

    original = series.copy(deep=True)

    profile_patterns(series)
    profile_capitalization(series)

    pd.testing.assert_series_equal(series, original)
