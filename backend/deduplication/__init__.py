"""Configurable exact record deduplication for DataDuck."""

from backend.deduplication.config import load_config, parse_config
from backend.deduplication.engine import deduplicate
from backend.deduplication.exceptions import (
    DeduplicationConfigurationError,
    DeduplicationError,
    DeduplicationExecutionError,
    InvalidDatasetError,
    UnknownStrategyError,
)
from backend.deduplication.models import (
    DeduplicationAudit,
    DeduplicationConfig,
    DeduplicationResult,
    DeduplicationStatistics,
    DuplicateGroup,
)
from backend.deduplication.registry import list_strategies

__all__ = [
    "DeduplicationAudit",
    "DeduplicationConfig",
    "DeduplicationConfigurationError",
    "DeduplicationError",
    "DeduplicationExecutionError",
    "DeduplicationResult",
    "DeduplicationStatistics",
    "DuplicateGroup",
    "InvalidDatasetError",
    "UnknownStrategyError",
    "deduplicate",
    "list_strategies",
    "load_config",
    "parse_config",
]
