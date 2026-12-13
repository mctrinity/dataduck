"""Configurable, non-destructive dataset validation engine."""

from backend.validation.config import load_config, parse_config
from backend.validation.engine import validate
from backend.validation.exceptions import (
    InvalidDatasetError,
    UnknownRuleError,
    ValidationConfigurationError,
    ValidationError,
    ValidationExecutionError,
)
from backend.validation.models import (
    RuleStatistics,
    ValidationConfig,
    ValidationResult,
    ValidationRule,
    ValidationStatistics,
    ValidationViolation,
)
from backend.validation.registry import list_rules

__all__ = [
    "InvalidDatasetError",
    "RuleStatistics",
    "UnknownRuleError",
    "ValidationConfig",
    "ValidationConfigurationError",
    "ValidationError",
    "ValidationExecutionError",
    "ValidationResult",
    "ValidationRule",
    "ValidationStatistics",
    "ValidationViolation",
    "list_rules",
    "load_config",
    "parse_config",
    "validate",
]
