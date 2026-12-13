"""Custom exceptions for the data validation engine."""


class ValidationError(Exception):
    """Base exception for validation engine errors."""


class ValidationConfigurationError(ValidationError):
    """Raised when a validation configuration is invalid."""


class UnknownRuleError(ValidationConfigurationError):
    """Raised when a validation rule is not supported."""


class InvalidDatasetError(ValidationError):
    """Raised when the input dataset is invalid."""


class ValidationExecutionError(ValidationError):
    """Raised when a validation rule cannot be executed."""
