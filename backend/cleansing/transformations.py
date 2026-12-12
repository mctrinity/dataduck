"""Core string transformations for data cleansing."""

import re
import unicodedata


def trim_whitespace(value: str) -> str:
    """Remove leading and trailing whitespace."""
    return value.strip()


def collapse_whitespace(value: str) -> str:
    """Replace consecutive whitespace with a single space."""
    return re.sub(r"\s+", " ", value)


def uppercase(value: str) -> str:
    """Convert a value to uppercase."""
    return value.upper()


def lowercase(value: str) -> str:
    """Convert a value to lowercase."""
    return value.lower()


def title_case(value: str) -> str:
    """Convert a value using Python title casing."""
    return value.title()


def remove_characters(value: str, characters: str) -> str:
    """Remove all occurrences of specified characters."""
    translation = str.maketrans("", "", characters)
    return value.translate(translation)


def replace_text(value: str, old: str, new: str) -> str:
    """Replace all occurrences of literal text."""
    return value.replace(old, new)


def regex_replace(
    value: str,
    pattern: str,
    replacement: str,
) -> str:
    """Replace all regular expression matches."""
    return re.sub(pattern, replacement, value)


def normalize_email_domain(value: str) -> str:
    """Lowercase a recognizable email domain."""
    if value.count("@") != 1:
        return value

    local_part, domain = value.split("@", 1)

    if not local_part or not domain:
        return value

    if any(char.isspace() for char in value):
        return value

    return f"{local_part}@{domain.lower()}"


def normalize_unicode(value: str, form: str) -> str:
    """Normalize a string using the specified Unicode form."""
    return unicodedata.normalize(form, value)
