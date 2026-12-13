"""Registry of supported dataset validation rules."""

from collections.abc import Callable, Mapping
from functools import partial
from types import MappingProxyType

from backend.validation import validators as v
from backend.validation.config import validate_rule
from backend.validation.exceptions import (
    UnknownRuleError,
    ValidationConfigurationError,
)
from backend.validation.models import ValidationRule

Validator = Callable[..., bool]
PreparedValidator = Callable[[str | None], bool]

VALIDATION_REGISTRY = MappingProxyType(
    {
        "required": v.required,
        "data_type": v.data_type,
        "email": v.email,
        "regex": v.regex,
        "numeric_range": v.numeric_range,
        "date_format": v.date_format,
        "allowed_values": v.allowed_values,
        "unique": v.unique,
        "length": v.length,
    }
)


def get_validator(rule: str) -> Validator:
    """Retrieve a registered validator by name."""
    if not isinstance(rule, str):
        raise UnknownRuleError("Rule name must be a string.")

    if rule not in VALIDATION_REGISTRY:
        raise UnknownRuleError(f"Unsupported validation rule: {rule!r}.")

    return VALIDATION_REGISTRY[rule]


def list_rules() -> tuple[str, ...]:
    """Return registered validation rule names."""
    return tuple(VALIDATION_REGISTRY)


def prepare_validator(
    rule: ValidationRule,
    *,
    value_counts: Mapping[str, int] | None = None,
) -> PreparedValidator:
    """Validate a rule and bind its validation parameters."""
    validated = validate_rule(rule)
    validator = get_validator(validated.rule)

    if validated.rule == "unique":
        if value_counts is None:
            raise ValidationConfigurationError(
                "Uniqueness validation requires column value counts."
            )

        return partial(
            validator,
            value_counts=dict(value_counts),
        )

    if value_counts is not None:
        raise ValidationConfigurationError(
            "Value counts are only supported by the unique rule."
        )

    return partial(validator, **validated.parameters)
