"""Exceptions for configurable pipeline orchestration."""


class PipelineError(Exception):
    """Base exception for pipeline orchestration errors."""


class PipelineConfigurationError(PipelineError):
    """Raised when pipeline configuration is invalid."""


class UnknownStageError(PipelineConfigurationError):
    """Raised when a configured pipeline stage is unsupported."""


class PipelineExecutionError(PipelineError):
    """Raised when pipeline execution encounters a technical failure."""


class PipelineOutputError(PipelineError):
    """Raised when pipeline output generation fails."""


class PipelineValidationPolicyError(PipelineError):
    """Raised when validation violations trigger the fail policy."""
