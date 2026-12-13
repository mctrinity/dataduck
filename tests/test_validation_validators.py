"""Unit tests for data validation rules."""

import pytest

from backend.validation import validators


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, False),
        ("", False),
        ("   ", False),
        ("Alice", True),
        ("0", True),
    ],
)
def test_required(value, expected):
    assert validators.required(value) is expected


@pytest.mark.parametrize(
    ("value", "expected_type", "expected"),
    [
        ("Alice", "string", True),
        ("123", "integer", True),
        ("-123", "integer", True),
        ("12.5", "integer", False),
        ("12.5", "decimal", True),
        ("1.5e3", "decimal", True),
        ("NaN", "decimal", False),
        ("true", "boolean", True),
        ("FALSE", "boolean", True),
        ("yes", "boolean", False),
    ],
)
def test_data_type(value, expected_type, expected):
    assert validators.data_type(value, expected_type) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("alice@example.com", True),
        ("alice+test@example.co.uk", True),
        ("alice.example.com", False),
        ("alice@example", False),
        ("alice @example.com", False),
    ],
)
def test_email(value, expected):
    assert validators.email(value) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("DD000001", True),
        ("DD123456", True),
        ("DD123", False),
        ("XX000001", False),
        ("DD000001-extra", False),
    ],
)
def test_regex(value, expected):
    assert validators.regex(value, r"DD[0-9]{6}") is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("0", True),
        ("50.5", True),
        ("100", True),
        ("-1", False),
        ("101", False),
        ("invalid", False),
        ("Infinity", False),
    ],
)
def test_numeric_range(value, expected):
    assert validators.numeric_range(value, 0, 100) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2024-02-29", True),
        ("2026-12-13", True),
        ("2026-02-29", False),
        ("2026-13-01", False),
        ("2026-1-01", False),
        ("13/12/2026", False),
    ],
)
def test_date_format(value, expected):
    assert validators.date_format(value, "%Y-%m-%d") is expected


@pytest.mark.parametrize(
    ("value", "case_sensitive", "expected"),
    [
        ("Male", True, True),
        ("male", True, False),
        ("male", False, True),
        ("Female", True, True),
        ("Unknown", False, False),
    ],
)
def test_allowed_values(value, case_sensitive, expected):
    assert (
        validators.allowed_values(
            value,
            ["Male", "Female"],
            case_sensitive=case_sensitive,
        )
        is expected
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("DD000001", True),
        ("DD000002", False),
        ("DD000003", False),
    ],
)
def test_unique(value, expected):
    counts = {
        "DD000001": 1,
        "DD000002": 2,
    }

    assert validators.unique(value, counts) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("A", False),
        ("AB", True),
        ("ABC", True),
        ("ABCDE", True),
        ("ABCDEF", False),
    ],
)
def test_length(value, expected):
    assert validators.length(value, 2, 5) is expected
