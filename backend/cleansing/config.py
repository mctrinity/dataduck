"""Loading and validation of cleansing rule configurations."""

import json
import re
from collections.abc import Sequence
from pathlib import Path

from backend.cleansing.exceptions import (
    CleansingConfigurationError,
    UnknownOperationError,
)
from backend.cleansing.models import CleansingConfig, CleansingRule

OPERATION_PARAMETERS: dict[str, frozenset[str]] = {
    "trim_whitespace": frozenset(),
    "collapse_whitespace": frozenset(),
    "uppercase": frozenset(),
    "lowercase": frozenset(),
    "title_case": frozenset(),
    "remove_characters": frozenset({"characters"}),
    "replace_text": frozenset({"old", "new"}),
    "regex_replace": frozenset({"pattern", "replacement"}),
    "normalize_email_domain": frozenset(),
    "normalize_unicode": frozenset({"form"}),
}

UNICODE_FORMS = frozenset({"NFC", "NFD", "NFKC", "NFKD"})


def validate_rule(rule: CleansingRule) -> CleansingRule:
    """Validate a rule and return a defensive copy."""
    if not isinstance(rule, CleansingRule):
        raise CleansingConfigurationError("Expected a CleansingRule.")

    if not isinstance(rule.column, str) or not rule.column.strip():
        raise CleansingConfigurationError("Rule column must be a non-empty string.")

    if not isinstance(rule.operation, str):
        raise CleansingConfigurationError("Rule operation must be a string.")

    if rule.operation not in OPERATION_PARAMETERS:
        raise UnknownOperationError(f"Unsupported operation: {rule.operation!r}.")

    if not isinstance(rule.parameters, dict):
        raise CleansingConfigurationError("Rule parameters must be a dictionary.")

    if not all(
        isinstance(key, str) and isinstance(value, str)
        for key, value in rule.parameters.items()
    ):
        raise CleansingConfigurationError("Parameter names and values must be strings.")

    parameters = dict(rule.parameters)
    expected = OPERATION_PARAMETERS[rule.operation]
    actual = set(parameters)

    missing = expected - actual
    unexpected = actual - expected

    if missing:
        raise CleansingConfigurationError(
            f"Missing parameters for {rule.operation!r}: {sorted(missing)}."
        )

    if unexpected:
        raise CleansingConfigurationError(
            f"Unexpected parameters for {rule.operation!r}: {sorted(unexpected)}."
        )

    if rule.operation == "remove_characters":
        if not parameters["characters"]:
            raise CleansingConfigurationError("characters must not be empty.")

    elif rule.operation == "replace_text":
        if not parameters["old"]:
            raise CleansingConfigurationError("old must not be empty.")

    elif rule.operation == "regex_replace":
        if not parameters["pattern"]:
            raise CleansingConfigurationError("pattern must not be empty.")

        try:
            compiled = re.compile(parameters["pattern"])
            compiled.sub(parameters["replacement"], "")
        except (re.error, IndexError) as exc:
            raise CleansingConfigurationError(
                f"Invalid regular expression or replacement: {exc}"
            ) from exc

    elif rule.operation == "normalize_unicode":
        if parameters["form"] not in UNICODE_FORMS:
            raise CleansingConfigurationError(
                "Unicode form must be NFC, NFD, NFKC, or NFKD."
            )

    return CleansingRule(
        column=rule.column,
        operation=rule.operation,
        parameters=parameters,
    )


def validate_config(
    config: CleansingConfig,
    columns: Sequence[str] | None = None,
) -> CleansingConfig:
    """Validate configuration and optionally its target columns."""
    if not isinstance(config, CleansingConfig):
        raise CleansingConfigurationError("Expected a CleansingConfig.")

    if not isinstance(config.name, str) or not config.name.strip():
        raise CleansingConfigurationError(
            "Configuration name must be a non-empty string."
        )

    if not isinstance(config.rules, tuple):
        raise CleansingConfigurationError("Configuration rules must be a tuple.")

    validated_rules = tuple(validate_rule(rule) for rule in config.rules)

    if columns is not None:
        available_columns = set(columns)

        for rule in validated_rules:
            if rule.column not in available_columns:
                raise CleansingConfigurationError(
                    f"Unknown target column: {rule.column!r}."
                )

    return CleansingConfig(
        name=config.name,
        rules=validated_rules,
    )


def parse_config(data: dict) -> CleansingConfig:
    """Parse and validate a dictionary-based configuration."""
    if not isinstance(data, dict):
        raise CleansingConfigurationError("Configuration must be a JSON object.")

    if set(data) != {"name", "rules"}:
        raise CleansingConfigurationError(
            "Configuration requires exactly name and rules."
        )

    if not isinstance(data["rules"], list):
        raise CleansingConfigurationError("Configuration rules must be a list.")

    rules = []

    for index, item in enumerate(data["rules"]):
        if not isinstance(item, dict):
            raise CleansingConfigurationError(f"Rule {index} must be an object.")

        required = {"column", "operation"}
        allowed = required | {"parameters"}

        if not required <= set(item) or not set(item) <= allowed:
            raise CleansingConfigurationError(
                f"Rule {index} contains invalid or missing fields."
            )

        rules.append(
            CleansingRule(
                column=item["column"],
                operation=item["operation"],
                parameters=item.get("parameters", {}),
            )
        )

    return validate_config(
        CleansingConfig(
            name=data["name"],
            rules=tuple(rules),
        )
    )


def load_config(file_path: str | Path) -> CleansingConfig:
    """Load a cleansing configuration from a JSON file."""
    try:
        content = Path(file_path).read_text(encoding="utf-8-sig")
        data = json.loads(content)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise CleansingConfigurationError(
            f"Unable to load cleansing configuration: {exc}"
        ) from exc

    return parse_config(data)
