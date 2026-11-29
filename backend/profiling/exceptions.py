"""Custom exceptions for dataset profiling."""


class ProfilingError(Exception):
    """Base exception for dataset profiling errors."""


class InvalidDatasetError(ProfilingError):
    """Raised when a dataset is unsuitable for profiling."""


class ProfilingConfigurationError(ProfilingError):
    """Raised when profiling configuration is invalid."""
