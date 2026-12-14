"""Service-level exceptions for the DataDuck API."""


class APIError(Exception):
    """Base exception for API service failures."""


class DatasetNotFoundError(APIError):
    """Raised when an uploaded dataset does not exist."""


class UnsupportedFileTypeError(APIError):
    """Raised when an unsupported file type is uploaded."""


class EmptyUploadError(APIError):
    """Raised when an uploaded file is empty."""


class UploadTooLargeError(APIError):
    """Raised when an upload exceeds the configured size limit."""


class InvalidDatasetError(APIError):
    """Raised when an uploaded dataset fails ingestion validation."""


class StorageError(APIError):
    """Raised when a local storage operation fails."""


class PipelineNotFoundError(APIError):
    """Raised when a requested pipeline is not approved."""


class PipelineServiceError(APIError):
    """Raised when pipeline configuration or execution fails."""


class ExecutionNotFoundError(APIError):
    """Raised when a pipeline execution does not exist."""


class ArtifactNotFoundError(APIError):
    """Raised when a requested execution artifact is unavailable."""


class DatasetIntegrityError(StorageError):
    """Raised when a stored dataset fails integrity verification."""
