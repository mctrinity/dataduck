"""Configuration parsing and validation for deduplication."""

import json
from collections.abc import Sequence
from pathlib import Path

from backend.deduplication.exceptions import (
    DeduplicationConfigurationError,
)
from backend.deduplication.models import DeduplicationConfig
from backend.deduplication.registry import get_strategy


def validate_config(
    config: DeduplicationConfig,
    columns: Sequence[str] | None = None,
) -> DeduplicationConfig:
    """Validate a deduplication configuration."""

    if not isinstance(config, DeduplicationConfig):
        raise DeduplicationConfigurationError(
            "Expected a DeduplicationConfig instance."
        )

    if not isinstance(config.name, str) or not config.name.strip():
        raise DeduplicationConfigurationError(
            "Configuration name must be a non-empty string."
        )

    get_strategy(config.strategy)

    matching_columns = config.matching_columns

    if matching_columns is not None:
        if not isinstance(matching_columns, tuple):
            raise DeduplicationConfigurationError(
                "Matching columns must be a tuple or None."
            )

        if not matching_columns:
            raise DeduplicationConfigurationError("Matching columns must not be empty.")

        for column in matching_columns:
            if not isinstance(column, str) or not column.strip():
                raise DeduplicationConfigurationError(
                    "Matching column names must be non-empty strings."
                )

        if len(set(matching_columns)) != len(matching_columns):
            raise DeduplicationConfigurationError(
                "Matching columns must not contain duplicates."
            )

        if columns is not None:
            missing_columns = [
                column for column in matching_columns if column not in columns
            ]

            if missing_columns:
                raise DeduplicationConfigurationError(
                    f"Matching columns not found: {missing_columns}"
                )

    return DeduplicationConfig(
        name=config.name,
        matching_columns=matching_columns,
        strategy=config.strategy,
    )


def parse_config(data: dict) -> DeduplicationConfig:
    """Parse a dictionary into a validated configuration."""

    if not isinstance(data, dict):
        raise DeduplicationConfigurationError("Configuration must be a JSON object.")

    allowed_fields = {
        "name",
        "matching_columns",
        "strategy",
    }

    if any(not isinstance(key, str) for key in data):
        raise DeduplicationConfigurationError(
            "Configuration field names must be strings."
        )

    unexpected_fields = set(data) - allowed_fields

    if unexpected_fields:
        raise DeduplicationConfigurationError(
            f"Unexpected configuration fields: {sorted(unexpected_fields)}"
        )

    if "name" not in data:
        raise DeduplicationConfigurationError("Configuration name is required.")

    matching_columns = data.get("matching_columns")

    if matching_columns is not None:
        if not isinstance(matching_columns, list):
            raise DeduplicationConfigurationError(
                "Matching columns must be a JSON array or null."
            )

        matching_columns = tuple(matching_columns)

    config = DeduplicationConfig(
        name=data["name"],
        matching_columns=matching_columns,
        strategy=data.get("strategy", "keep_first"),
    )

    return validate_config(config)


def load_config(file_path: str | Path) -> DeduplicationConfig:
    """Load and validate a JSON configuration file."""

    path = Path(file_path)

    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise DeduplicationConfigurationError(
            f"Unable to load configuration from {path}: {exc}"
        ) from exc

    return parse_config(data)
