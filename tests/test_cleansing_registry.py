"""Automated tests for the cleansing transformation registry."""

import pytest

from backend.cleansing import transformations as t
from backend.cleansing.config import OPERATION_PARAMETERS
from backend.cleansing.exceptions import (
    CleansingConfigurationError,
    UnknownOperationError,
)
from backend.cleansing.models import CleansingRule
from backend.cleansing.registry import (
    TRANSFORMATION_REGISTRY,
    get_operation,
    list_operations,
    prepare_transformation,
)


@pytest.mark.parametrize(
    ("operation", "expected"),
    [
        ("trim_whitespace", t.trim_whitespace),
        ("collapse_whitespace", t.collapse_whitespace),
        ("uppercase", t.uppercase),
        ("lowercase", t.lowercase),
        ("title_case", t.title_case),
        ("remove_characters", t.remove_characters),
        ("replace_text", t.replace_text),
        ("regex_replace", t.regex_replace),
        ("normalize_email_domain", t.normalize_email_domain),
        ("normalize_unicode", t.normalize_unicode),
    ],
)
def test_get_operation(operation, expected):
    assert get_operation(operation) is expected


def test_registry_operation_count():
    assert len(TRANSFORMATION_REGISTRY) == 10


def test_registry_matches_configuration():
    assert set(TRANSFORMATION_REGISTRY) == set(OPERATION_PARAMETERS)


def test_list_operations():
    assert isinstance(list_operations(), tuple)
    assert list_operations() == tuple(TRANSFORMATION_REGISTRY)


def test_operation_names_are_unique():
    operations = list_operations()

    assert len(operations) == len(set(operations))


def test_registry_is_immutable():
    with pytest.raises(TypeError):
        TRANSFORMATION_REGISTRY["unsupported"] = t.uppercase


def test_registry_prevents_overwriting():
    with pytest.raises(TypeError):
        TRANSFORMATION_REGISTRY["uppercase"] = t.lowercase


@pytest.mark.parametrize(
    "operation",
    ["unsupported", "", "UPPERCASE", " uppercase "],
)
def test_unknown_operation(operation):
    with pytest.raises(UnknownOperationError):
        get_operation(operation)


@pytest.mark.parametrize(
    "operation",
    [None, 123, True, [], {}],
)
def test_invalid_operation_type(operation):
    with pytest.raises(UnknownOperationError):
        get_operation(operation)


@pytest.mark.parametrize(
    ("operation", "parameters", "value", "expected"),
    [
        ("trim_whitespace", {}, "  London  ", "London"),
        ("collapse_whitespace", {}, "London   Road", "London Road"),
        ("uppercase", {}, "london", "LONDON"),
        ("lowercase", {}, "LONDON", "london"),
        ("title_case", {}, "mICHAEL", "Michael"),
        (
            "remove_characters",
            {"characters": "-#"},
            "AB-123#",
            "AB123",
        ),
        (
            "replace_text",
            {"old": "Limited", "new": "Ltd"},
            "Example Limited",
            "Example Ltd",
        ),
        (
            "regex_replace",
            {"pattern": r"\D+", "replacement": ""},
            "AB-00123",
            "00123",
        ),
        (
            "normalize_email_domain",
            {},
            "Michael@EXAMPLE.COM",
            "Michael@example.com",
        ),
        (
            "normalize_unicode",
            {"form": "NFKC"},
            "\uff21\uff22\uff23",
            "ABC",
        ),
    ],
)
def test_prepare_transformation(operation, parameters, value, expected):
    rule = CleansingRule(
        column="test_column",
        operation=operation,
        parameters=parameters,
    )

    transform = prepare_transformation(rule)

    assert callable(transform)
    assert transform(value) == expected


def test_prepared_transformation_is_reusable():
    rule = CleansingRule(
        column="name",
        operation="uppercase",
    )

    transform = prepare_transformation(rule)

    assert transform("london") == "LONDON"
    assert transform("manila") == "MANILA"
    assert transform("tokyo") == "TOKYO"


def test_prepared_transformation_parameter_isolation():
    parameters = {"old": "Limited", "new": "Ltd"}

    rule = CleansingRule(
        column="company",
        operation="replace_text",
        parameters=parameters,
    )

    transform = prepare_transformation(rule)

    parameters["new"] = "Corporation"

    assert transform("Example Limited") == "Example Ltd"


def test_prepare_unknown_operation():
    rule = CleansingRule(
        column="name",
        operation="unsupported",
    )

    with pytest.raises(UnknownOperationError):
        prepare_transformation(rule)


@pytest.mark.parametrize(
    "rule",
    [
        None,
        {},
        "uppercase",
        CleansingRule(column="", operation="uppercase"),
        CleansingRule(column="name", operation="replace_text"),
        CleansingRule(
            column="name",
            operation="uppercase",
            parameters={"unexpected": "value"},
        ),
        CleansingRule(
            column="name",
            operation="regex_replace",
            parameters={"pattern": "[", "replacement": ""},
        ),
        CleansingRule(
            column="name",
            operation="normalize_unicode",
            parameters={"form": "INVALID"},
        ),
    ],
)
def test_prepare_invalid_rule(rule):
    with pytest.raises(CleansingConfigurationError):
        prepare_transformation(rule)
