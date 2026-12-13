"""Core validation functions for dataset quality assessment."""

import re
from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal, InvalidOperation

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+")

INTEGER_PATTERN = re.compile(r"[+-]?[0-9]+")

DECIMAL_PATTERN = re.compile(
    r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
    r"(?:[eE][+-]?[0-9]+)?"
)

SUPPORTED_DATA_TYPES = frozenset({"string", "integer", "decimal", "boolean"})


def is_missing(value: str | None) -> bool:
    """Determine whether a value is null, empty, or whitespace-only."""
    return value is None or not value.strip()


def required(value: str | None) -> bool:
    """Validate that a mandatory value is present."""
    return not is_missing(value)


def data_type(value: str, expected_type: str) -> bool:
    """Validate whether a value represents the expected data type."""
    if expected_type == "string":
        return isinstance(value, str)

    if expected_type == "integer":
        return INTEGER_PATTERN.fullmatch(value) is not None

    if expected_type == "decimal":
        return DECIMAL_PATTERN.fullmatch(value) is not None

    if expected_type == "boolean":
        return value.lower() in {"true", "false"}

    raise ValueError(f"Unsupported data type: {expected_type!r}.")


def email(value: str) -> bool:
    """Validate a basic email address format."""
    return EMAIL_PATTERN.fullmatch(value) is not None


def regex(value: str, pattern: str) -> bool:
    """Validate a value against a complete regular expression."""
    return re.fullmatch(pattern, value) is not None


def numeric_range(
    value: str,
    minimum: int | float,
    maximum: int | float,
) -> bool:
    """Validate that a numeric value falls within inclusive boundaries."""
    if DECIMAL_PATTERN.fullmatch(value) is None:
        return False

    try:
        number = Decimal(value)
        lower = Decimal(str(minimum))
        upper = Decimal(str(maximum))
    except InvalidOperation:
        return False

    return number.is_finite() and lower <= number <= upper


def date_format(value: str, format: str) -> bool:
    """Validate a calendar date or timestamp against a format."""
    try:
        parsed = datetime.strptime(value, format)
    except ValueError:
        return False

    return parsed.strftime(format) == value


def allowed_values(
    value: str,
    values: list[str],
    case_sensitive: bool = True,
) -> bool:
    """Validate membership in a configured collection of values."""
    if case_sensitive:
        return value in values

    normalized = value.casefold()
    return any(normalized == item.casefold() for item in values)


def unique(
    value: str,
    value_counts: Mapping[str, int],
) -> bool:
    """Validate uniqueness using precomputed column value counts."""
    return value_counts.get(value, 0) == 1


def length(
    value: str,
    minimum: int,
    maximum: int,
) -> bool:
    """Validate string length against inclusive boundaries."""
    return minimum <= len(value) <= maximum
