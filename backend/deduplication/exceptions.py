"""Exceptions raised by the deduplication engine."""


class DeduplicationError(Exception):
    """Base exception for deduplication errors."""


class DeduplicationConfigurationError(DeduplicationError):
    """Raised when a deduplication configuration is invalid."""


class UnknownStrategyError(DeduplicationConfigurationError):
    """Raised when a deduplication strategy is unsupported."""


class InvalidDatasetError(DeduplicationError):
    """Raised when the input dataset is invalid."""


class DeduplicationExecutionError(DeduplicationError):
    """Raised when deduplication execution fails."""
