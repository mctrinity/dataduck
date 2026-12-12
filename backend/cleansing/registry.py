"""Registry of supported cleansing transformations."""

from collections.abc import Callable
from functools import partial
from types import MappingProxyType

from backend.cleansing import transformations as t
from backend.cleansing.config import validate_rule
from backend.cleansing.exceptions import UnknownOperationError
from backend.cleansing.models import CleansingRule

Transformation = Callable[..., str]
PreparedTransformation = Callable[[str], str]

TRANSFORMATION_REGISTRY = MappingProxyType(
    {
        "trim_whitespace": t.trim_whitespace,
        "collapse_whitespace": t.collapse_whitespace,
        "uppercase": t.uppercase,
        "lowercase": t.lowercase,
        "title_case": t.title_case,
        "remove_characters": t.remove_characters,
        "replace_text": t.replace_text,
        "regex_replace": t.regex_replace,
        "normalize_email_domain": t.normalize_email_domain,
        "normalize_unicode": t.normalize_unicode,
    }
)


def get_operation(operation: str) -> Transformation:
    """Retrieve a registered transformation by name."""
    if not isinstance(operation, str):
        raise UnknownOperationError("Operation name must be a string.")

    if operation not in TRANSFORMATION_REGISTRY:
        raise UnknownOperationError(f"Unsupported operation: {operation!r}.")

    return TRANSFORMATION_REGISTRY[operation]


def list_operations() -> tuple[str, ...]:
    """Return registered operation names."""
    return tuple(TRANSFORMATION_REGISTRY)


def prepare_transformation(
    rule: CleansingRule,
) -> PreparedTransformation:
    """Validate a rule and bind its transformation parameters."""
    validated = validate_rule(rule)
    operation = get_operation(validated.operation)

    return partial(operation, **validated.parameters)
