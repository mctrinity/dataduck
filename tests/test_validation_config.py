"""Unit tests for validation configuration."""

import json

import pytest

from backend.validation.config import (
    load_config,
    parse_config,
    validate_config,
)
from backend.validation.exceptions import (
    UnknownRuleError,
    ValidationConfigurationError,
)


def test_parse_valid_config():
    config = parse_config(
        {
            "name": "customer_validation",
            "rules": [
                {"column": "customer_id", "rule": "required"},
                {"column": "customer_id", "rule": "unique"},
                {
                    "column": "email",
                    "rule": "email",
                },
            ],
        }
    )

    assert config.name == "customer_validation"
    assert len(config.rules) == 3
    assert config.rules[0].column == "customer_id"
    assert config.rules[0].rule == "required"
    assert config.rules[0].parameters == {}


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"name": "", "rules": []},
        {"name": "test"},
        {"name": "test", "rules": "invalid"},
        {"name": "test", "rules": [], "unexpected": True},
    ],
)
def test_invalid_config_structure(data):
    with pytest.raises(ValidationConfigurationError):
        parse_config(data)


@pytest.mark.parametrize(
    "rule",
    [
        {"column": "", "rule": "required"},
        {"column": "email"},
        {"rule": "required"},
        {"column": "email", "rule": "required", "extra": True},
        {"column": "email", "rule": "required", "parameters": []},
    ],
)
def test_invalid_rule_structure(rule):
    with pytest.raises(ValidationConfigurationError):
        parse_config({"name": "test", "rules": [rule]})


def test_unknown_rule():
    with pytest.raises(UnknownRuleError):
        parse_config(
            {
                "name": "test",
                "rules": [{"column": "email", "rule": "unsupported"}],
            }
        )


@pytest.mark.parametrize(
    ("rule", "parameters"),
    [
        ("required", {"unexpected": True}),
        ("data_type", {}),
        ("data_type", {"expected_type": "unsupported"}),
        ("regex", {"pattern": "["}),
        ("numeric_range", {"minimum": 100, "maximum": 0}),
        ("numeric_range", {"minimum": True, "maximum": 100}),
        ("date_format", {"format": "%Q"}),
        ("allowed_values", {"values": []}),
        ("allowed_values", {"values": [1, 2]}),
        (
            "allowed_values",
            {"values": ["Male"], "case_sensitive": "false"},
        ),
        ("length", {"minimum": -1, "maximum": 10}),
        ("length", {"minimum": 10, "maximum": 5}),
        ("length", {"minimum": 1.5, "maximum": 10}),
    ],
)
def test_invalid_rule_parameters(rule, parameters):
    with pytest.raises(ValidationConfigurationError):
        parse_config(
            {
                "name": "test",
                "rules": [
                    {
                        "column": "value",
                        "rule": rule,
                        "parameters": parameters,
                    }
                ],
            }
        )


def test_missing_dataset_column():
    config = parse_config(
        {
            "name": "test",
            "rules": [{"column": "email", "rule": "required"}],
        }
    )

    with pytest.raises(ValidationConfigurationError):
        validate_config(config, columns=["customer_id"])


def test_empty_rules():
    config = parse_config({"name": "test", "rules": []})

    assert config.rules == ()


def test_load_config(tmp_path):
    path = tmp_path / "validation.json"

    path.write_text(
        json.dumps(
            {
                "name": "test",
                "rules": [{"column": "email", "rule": "email"}],
            }
        ),
        encoding="utf-8",
    )

    config = load_config(path)

    assert config.name == "test"
    assert len(config.rules) == 1
    assert config.rules[0].rule == "email"


def test_load_invalid_json(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{invalid json}", encoding="utf-8")

    with pytest.raises(ValidationConfigurationError):
        load_config(path)


def test_load_missing_file(tmp_path):
    with pytest.raises(ValidationConfigurationError):
        load_config(tmp_path / "missing.json")


def test_customer_validation_config():
    config = load_config("configs/rules/customer_validation.json")

    assert config.name == "customer_data_validation"
    assert len(config.rules) == 21
