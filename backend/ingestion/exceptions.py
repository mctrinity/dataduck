"""Custom exceptions for dataset ingestion."""


class IngestionError(Exception):
    """Base exception for dataset ingestion failures."""


class DatasetFileError(IngestionError):
    """Raised when a dataset file cannot be accessed."""


class DatasetEncodingError(IngestionError):
    """Raised when a dataset cannot be decoded."""


class DatasetFormatError(IngestionError):
    """Raised when a dataset contains malformed records."""


class DatasetHeaderError(DatasetFormatError):
    """Raised when dataset column headers are invalid."""


class DatasetEmptyError(DatasetFormatError):
    """Raised when a dataset contains no data records."""
