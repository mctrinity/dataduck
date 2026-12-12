"""Custom exceptions for the data cleansing engine."""


class CleansingError(Exception):
    """Base exception for cleansing failures."""


class CleansingConfigurationError(CleansingError):
    """Raised when cleansing configuration is invalid."""


class InvalidDatasetError(CleansingError):
    """Raised when the input dataset is invalid."""


class UnknownOperationError(CleansingConfigurationError):
    """Raised when a cleansing operation is unsupported."""


class TransformationError(CleansingError):
    """Raised when a transformation cannot be completed."""
