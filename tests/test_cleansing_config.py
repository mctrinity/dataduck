"""Automated tests for cleansing configuration validation."""

import json
from dataclasses import asdict

import pytest

from backend.cleansing.config import (
    OPERATION_PARAMETERS,
    load_config,
    parse_config,
    validate_config,
    validate_rule,
)
from backend.cleansing.exceptions import (
    CleansingConfigurationError,
    UnknownOperationError,
)
from backend.cleansing.models import CleansingConfig, CleansingRule


def make_config(rules):
    """Create a dictionary-based test configuration."""
    return {"name": "test_config", "rules": rules}


@pytest.mark.parametrize(
    ("operation", "parameters"),
    [
        ("trim_whitespace", {}),
        ("collapse_whitespace", {}),
        ("uppercase", {}),
        ("lowercase", {}),
        ("title_case", {}),
        ("remove_characters", {"characters": "-#"}),
        ("replace_text", {"old": "Limited", "new": "Ltd"}),
        ("regex_replace", {"pattern": r"\d+", "replacement": ""}),
        ("normalize_email_domain", {}),
        ("normalize_unicode", {"form": "NFC"}),
    ],
)
def test_supported_operations(operation, parameters):
    config = parse_config(
        make_config(
            [
                {
                    "column": "name",
                    "operation": operation,
                    "parameters": parameters,
                }
            ]
        )
    )

    assert config.rules[0].operation == operation
    assert config.rules[0].parameters == parameters


def test_operation_count():
    assert len(OPERATION_PARAMETERS) == 10


def test_empty_rule_collection():
    config = parse_config(make_config([]))

    assert config.rules == ()


def test_optional_parameters():
    config = parse_config(make_config([{"column": "name", "operation": "uppercase"}]))

    assert config.rules[0].parameters == {}


def test_rule_order_preserved():
    config = parse_config(
        make_config(
            [
                {"column": "name", "operation": "trim_whitespace"},
                {"column": "name", "operation": "title_case"},
                {"column": "name", "operation": "trim_whitespace"},
            ]
        )
    )

    assert tuple(rule.operation for rule in config.rules) == (
        "trim_whitespace",
        "title_case",
        "trim_whitespace",
    )


@pytest.mark.parametrize("data", [None, [], "", 123, True])
def test_invalid_configuration_object(data):
    with pytest.raises(CleansingConfigurationError):
        parse_config(data)


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"name": "test"},
        {"rules": []},
        {"name": "test", "rules": [], "extra": True},
    ],
)
def test_invalid_configuration_fields(data):
    with pytest.raises(CleansingConfigurationError):
        parse_config(data)


@pytest.mark.parametrize("name", ["", " ", None, 123, True])
def test_invalid_configuration_name(name):
    with pytest.raises(CleansingConfigurationError):
        parse_config({"name": name, "rules": []})


@pytest.mark.parametrize("rules", [None, {}, "", 123, ()])
def test_invalid_rule_collection(rules):
    with pytest.raises(CleansingConfigurationError):
        parse_config(make_config(rules))


@pytest.mark.parametrize(
    "rule",
    [
        None,
        [],
        "uppercase",
        {},
        {"column": "name"},
        {"operation": "uppercase"},
        {
            "column": "name",
            "operation": "uppercase",
            "extra": True,
        },
    ],
)
def test_invalid_rule_structure(rule):
    with pytest.raises(CleansingConfigurationError):
        parse_config(make_config([rule]))


@pytest.mark.parametrize("column", ["", " ", "\t", None, 123])
def test_invalid_column_name(column):
    with pytest.raises(CleansingConfigurationError):
        validate_rule(CleansingRule(column, "uppercase"))


@pytest.mark.parametrize("operation", ["unsupported", "", "UPPERCASE"])
def test_unknown_operation(operation):
    with pytest.raises(UnknownOperationError):
        validate_rule(CleansingRule("name", operation))


@pytest.mark.parametrize("operation", [None, 123, True, []])
def test_invalid_operation_type(operation):
    with pytest.raises(CleansingConfigurationError):
        validate_rule(CleansingRule("name", operation))


@pytest.mark.parametrize("parameters", [None, [], "", 123])
def test_invalid_parameter_container(parameters):
    with pytest.raises(CleansingConfigurationError):
        validate_rule(CleansingRule("name", "uppercase", parameters))


@pytest.mark.parametrize(
    ("operation", "parameters"),
    [
        ("uppercase", {"extra": "value"}),
        ("remove_characters", {}),
        ("remove_characters", {"characters": ""}),
        ("remove_characters", {"characters": 123}),
        ("replace_text", {"old": "x"}),
        ("replace_text", {"new": "x"}),
        ("replace_text", {"old": "", "new": "x"}),
        ("replace_text", {"old": "x", "new": None}),
        ("regex_replace", {"pattern": "", "replacement": ""}),
        ("regex_replace", {"pattern": "[", "replacement": ""}),
        ("regex_replace", {"pattern": "(a)", "replacement": r"\2"}),
        ("normalize_unicode", {}),
        ("normalize_unicode", {"form": "INVALID"}),
        ("normalize_unicode", {"form": "nfc"}),
        ("uppercase", {1: "value"}),
    ],
)
def test_invalid_parameters(operation, parameters):
    with pytest.raises(CleansingConfigurationError):
        validate_rule(CleansingRule("name", operation, parameters))


@pytest.mark.parametrize("form", ["NFC", "NFD", "NFKC", "NFKD"])
def test_valid_unicode_forms(form):
    rule = validate_rule(CleansingRule("name", "normalize_unicode", {"form": form}))

    assert rule.parameters["form"] == form


def test_empty_replacement_allowed():
    rule = validate_rule(
        CleansingRule(
            "name",
            "replace_text",
            {"old": "-", "new": ""},
        )
    )

    assert rule.parameters["new"] == ""


def test_unknown_target_column():
    config = CleansingConfig(
        "test",
        (CleansingRule("missing", "uppercase"),),
    )

    with pytest.raises(
        CleansingConfigurationError,
        match="Unknown target column",
    ):
        validate_config(config, columns=["name"])


def test_case_sensitive_target_column():
    config = CleansingConfig(
        "test",
        (CleansingRule("Name", "uppercase"),),
    )

    with pytest.raises(CleansingConfigurationError):
        validate_config(config, columns=["name"])


def test_column_name_preserved():
    config = CleansingConfig(
        "test",
        (CleansingRule(" name ", "uppercase"),),
    )

    validated = validate_config(config, columns=[" name "])

    assert validated.rules[0].column == " name "


def test_defensive_parameter_copy():
    parameters = {"old": "Limited", "new": "Ltd"}

    config = CleansingConfig(
        "test",
        (CleansingRule("company", "replace_text", parameters),),
    )

    validated = validate_config(config)

    parameters["new"] = "CHANGED"

    assert validated.rules[0].parameters["new"] == "Ltd"
    assert validated is not config
    assert validated.rules[0] is not config.rules[0]


def test_configuration_serialization():
    config = parse_config(make_config([{"column": "name", "operation": "uppercase"}]))

    serialized = json.dumps(asdict(config), allow_nan=False)

    assert parse_config(json.loads(serialized)) == config


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_load_valid_configuration(tmp_path, encoding):
    path = tmp_path / "rules.json"

    path.write_text(
        json.dumps(make_config([{"column": "name", "operation": "uppercase"}])),
        encoding=encoding,
    )

    config = load_config(path)

    assert config.name == "test_config"
    assert len(config.rules) == 1


def test_load_string_path(tmp_path):
    path = tmp_path / "rules.json"

    path.write_text(
        json.dumps(make_config([])),
        encoding="utf-8",
    )

    assert load_config(str(path)).rules == ()


def test_load_missing_file(tmp_path):
    with pytest.raises(CleansingConfigurationError):
        load_config(tmp_path / "missing.json")


def test_load_directory(tmp_path):
    with pytest.raises(CleansingConfigurationError):
        load_config(tmp_path)


@pytest.mark.parametrize("content", ["", "{", "not json", "null"])
def test_load_invalid_json(tmp_path, content):
    path = tmp_path / "invalid.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(CleansingConfigurationError):
        load_config(path)


def test_load_invalid_encoding(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_bytes(b"\xff\xfe\xff")

    with pytest.raises(CleansingConfigurationError):
        load_config(path)


def test_invalid_config_model():
    with pytest.raises(CleansingConfigurationError):
        validate_config({})


def test_invalid_model_rule_collection():
    config = CleansingConfig("test", [])

    with pytest.raises(CleansingConfigurationError):
        validate_config(config)


def test_invalid_rule_model():
    with pytest.raises(CleansingConfigurationError):
        validate_rule({})
