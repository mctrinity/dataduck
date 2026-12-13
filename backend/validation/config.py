"""Loading and validation of dataset validation configurations."""

import json
import math
import re
from collections.abc import Sequence
from copy import deepcopy
from datetime import datetime
from pathlib import Path

from backend.validation.exceptions import (
    UnknownRuleError,
    ValidationConfigurationError,
)
from backend.validation.models import (
    ParameterValue,
    ValidationConfig,
    ValidationRule,
)
from backend.validation.validators import SUPPORTED_DATA_TYPES

RULE_PARAMETERS: dict[str, frozenset[str]] = {
    "required": frozenset(),
    "data_type": frozenset({"expected_type"}),
    "email": frozenset(),
    "regex": frozenset({"pattern"}),
    "numeric_range": frozenset({"minimum", "maximum"}),
    "date_format": frozenset({"format"}),
    "allowed_values": frozenset({"values"}),
    "unique": frozenset(),
    "length": frozenset({"minimum", "maximum"}),
}

OPTIONAL_PARAMETERS: dict[str, frozenset[str]] = {
    "allowed_values": frozenset({"case_sensitive"}),
}


def _require_string(value: object, name: str) -> None:
    """Require a non-empty string parameter."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationConfigurationError(f"{name} must be a non-empty string.")


def _is_number(value: object) -> bool:
    """Determine whether a parameter is a finite numeric value."""
    if isinstance(value, bool):
        return False

    if isinstance(value, int):
        return True

    return isinstance(value, float) and math.isfinite(value)


def _validate_parameters(
    rule: str,
    parameters: dict[str, ParameterValue],
) -> None:
    """Validate rule-specific parameter values."""
    if rule == "data_type":
        expected_type = parameters["expected_type"]

        if (
            not isinstance(expected_type, str)
            or expected_type not in SUPPORTED_DATA_TYPES
        ):
            raise ValidationConfigurationError(
                f"Unsupported data type: {expected_type!r}."
            )

    elif rule == "regex":
        pattern = parameters["pattern"]
        _require_string(pattern, "pattern")

        try:
            re.compile(pattern)
        except re.error as exc:
            raise ValidationConfigurationError(
                f"Invalid regular expression: {exc}"
            ) from exc

    elif rule == "numeric_range":
        minimum = parameters["minimum"]
        maximum = parameters["maximum"]

        if not _is_number(minimum) or not _is_number(maximum):
            raise ValidationConfigurationError(
                "Numeric boundaries must be finite numbers."
            )

        if minimum > maximum:
            raise ValidationConfigurationError("minimum must not exceed maximum.")

    elif rule == "date_format":
        date_pattern = parameters["format"]
        _require_string(date_pattern, "format")

        try:
            sample = datetime(2024, 6, 15, 13, 45, 30)
            formatted = sample.strftime(date_pattern)
            datetime.strptime(formatted, date_pattern)
        except (ValueError, OverflowError) as exc:
            raise ValidationConfigurationError(
                f"Invalid date format: {date_pattern!r}."
            ) from exc

    elif rule == "allowed_values":
        values = parameters["values"]

        if (
            not isinstance(values, list)
            or not values
            or not all(isinstance(item, str) for item in values)
        ):
            raise ValidationConfigurationError(
                "values must be a non-empty list of strings."
            )

        case_sensitive = parameters.get("case_sensitive", True)

        if not isinstance(case_sensitive, bool):
            raise ValidationConfigurationError("case_sensitive must be a boolean.")

    elif rule == "length":
        minimum = parameters["minimum"]
        maximum = parameters["maximum"]

        if type(minimum) is not int or type(maximum) is not int:
            raise ValidationConfigurationError("Length boundaries must be integers.")

        if minimum < 0 or maximum < minimum:
            raise ValidationConfigurationError(
                "Length boundaries must satisfy 0 <= minimum <= maximum."
            )


def validate_rule(rule: ValidationRule) -> ValidationRule:
    """Validate a rule and return a defensive copy."""
    if not isinstance(rule, ValidationRule):
        raise ValidationConfigurationError("Expected a ValidationRule.")

    _require_string(rule.column, "Rule column")

    if not isinstance(rule.rule, str):
        raise ValidationConfigurationError("Rule name must be a string.")

    if rule.rule not in RULE_PARAMETERS:
        raise UnknownRuleError(f"Unsupported validation rule: {rule.rule!r}.")

    if not isinstance(rule.parameters, dict):
        raise ValidationConfigurationError("Rule parameters must be a dictionary.")

    if not all(isinstance(key, str) for key in rule.parameters):
        raise ValidationConfigurationError("Parameter names must be strings.")

    required = RULE_PARAMETERS[rule.rule]
    optional = OPTIONAL_PARAMETERS.get(rule.rule, frozenset())
    actual = set(rule.parameters)

    missing = required - actual
    unexpected = actual - (required | optional)

    if missing:
        raise ValidationConfigurationError(
            f"Missing parameters for {rule.rule!r}: {sorted(missing)}."
        )

    if unexpected:
        raise ValidationConfigurationError(
            f"Unexpected parameters for {rule.rule!r}: {sorted(unexpected)}."
        )

    _validate_parameters(rule.rule, rule.parameters)

    return ValidationRule(
        column=rule.column,
        rule=rule.rule,
        parameters=deepcopy(rule.parameters),
    )


def validate_config(
    config: ValidationConfig,
    columns: Sequence[str] | None = None,
) -> ValidationConfig:
    """Validate configuration and optionally its target columns."""
    if not isinstance(config, ValidationConfig):
        raise ValidationConfigurationError("Expected a ValidationConfig.")

    _require_string(config.name, "Configuration name")

    if not isinstance(config.rules, tuple):
        raise ValidationConfigurationError("Configuration rules must be a tuple.")

    validated_rules = tuple(validate_rule(rule) for rule in config.rules)

    if columns is not None:
        available_columns = set(columns)

        for rule in validated_rules:
            if rule.column not in available_columns:
                raise ValidationConfigurationError(
                    f"Unknown target column: {rule.column!r}."
                )

    return ValidationConfig(
        name=config.name,
        rules=validated_rules,
    )


def parse_config(data: dict) -> ValidationConfig:
    """Parse and validate a dictionary-based configuration."""
    if not isinstance(data, dict):
        raise ValidationConfigurationError("Configuration must be a JSON object.")

    if set(data) != {"name", "rules"}:
        raise ValidationConfigurationError(
            "Configuration requires exactly name and rules."
        )

    if not isinstance(data["rules"], list):
        raise ValidationConfigurationError("Configuration rules must be a list.")

    rules = []

    for index, item in enumerate(data["rules"]):
        if not isinstance(item, dict):
            raise ValidationConfigurationError(f"Rule {index} must be an object.")

        required = {"column", "rule"}
        allowed = required | {"parameters"}

        if not required <= set(item) or not set(item) <= allowed:
            raise ValidationConfigurationError(
                f"Rule {index} contains invalid or missing fields."
            )

        rules.append(
            ValidationRule(
                column=item["column"],
                rule=item["rule"],
                parameters=item.get("parameters", {}),
            )
        )

    return validate_config(
        ValidationConfig(
            name=data["name"],
            rules=tuple(rules),
        )
    )


def load_config(file_path: str | Path) -> ValidationConfig:
    """Load a validation configuration from a JSON file."""
    try:
        content = Path(file_path).read_text(encoding="utf-8-sig")
        data = json.loads(content)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValidationConfigurationError(
            f"Unable to load validation configuration: {exc}"
        ) from exc

    return parse_config(data)
