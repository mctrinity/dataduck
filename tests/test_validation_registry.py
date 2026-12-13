"""Unit tests for the validation rule registry."""

import pytest

from backend.validation import validators
from backend.validation.exceptions import (
    UnknownRuleError,
    ValidationConfigurationError,
)
from backend.validation.models import ValidationRule
from backend.validation.registry import (
    get_validator,
    list_rules,
    prepare_validator,
)


def test_registered_rules():
    assert set(list_rules()) == {
        "required",
        "data_type",
        "email",
        "regex",
        "numeric_range",
        "date_format",
        "allowed_values",
        "unique",
        "length",
    }


@pytest.mark.parametrize(
    ("rule", "expected"),
    [
        ("required", validators.required),
        ("data_type", validators.data_type),
        ("email", validators.email),
        ("regex", validators.regex),
        ("numeric_range", validators.numeric_range),
        ("date_format", validators.date_format),
        ("allowed_values", validators.allowed_values),
        ("unique", validators.unique),
        ("length", validators.length),
    ],
)
def test_get_validator(rule, expected):
    assert get_validator(rule) is expected


def test_unknown_validator():
    with pytest.raises(UnknownRuleError):
        get_validator("unsupported")


def test_prepare_required():
    rule = ValidationRule(
        column="first_name",
        rule="required",
    )

    validator = prepare_validator(rule)

    assert validator("Alice") is True
    assert validator("") is False
    assert validator(None) is False


def test_prepare_parameterized_validator():
    rule = ValidationRule(
        column="age",
        rule="numeric_range",
        parameters={"minimum": 18, "maximum": 100},
    )

    validator = prepare_validator(rule)

    assert validator("18") is True
    assert validator("65") is True
    assert validator("17") is False
    assert validator("101") is False


def test_prepare_unique_validator():
    rule = ValidationRule(
        column="customer_id",
        rule="unique",
    )

    validator = prepare_validator(
        rule,
        value_counts={
            "DD000001": 1,
            "DD000002": 2,
        },
    )

    assert validator("DD000001") is True
    assert validator("DD000002") is False


def test_unique_requires_value_counts():
    rule = ValidationRule(
        column="customer_id",
        rule="unique",
    )

    with pytest.raises(ValidationConfigurationError):
        prepare_validator(rule)


def test_non_unique_rejects_value_counts():
    rule = ValidationRule(
        column="email",
        rule="email",
    )

    with pytest.raises(ValidationConfigurationError):
        prepare_validator(rule, value_counts={"test": 1})


def test_prepare_invalid_parameters():
    rule = ValidationRule(
        column="customer_id",
        rule="regex",
        parameters={"pattern": "["},
    )

    with pytest.raises(ValidationConfigurationError):
        prepare_validator(rule)


def test_prepared_unique_preserves_context():
    rule = ValidationRule(
        column="customer_id",
        rule="unique",
    )

    counts = {"DD000001": 1}

    validator = prepare_validator(
        rule,
        value_counts=counts,
    )

    counts["DD000001"] = 2

    assert validator("DD000001") is True
