"""Dataset upload and retrieval services."""

import hashlib
import logging
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import BinaryIO
from uuid import UUID, uuid4

from pydantic import ValidationError

from backend.api.config import (
    MAX_UPLOAD_SIZE_BYTES,
    UPLOAD_CHUNK_SIZE_BYTES,
    UPLOADS_DIRECTORY,
)
from backend.api.exceptions import (
    DatasetIntegrityError,
    DatasetNotFoundError,
    EmptyUploadError,
    InvalidDatasetError,
    StorageError,
    UnsupportedFileTypeError,
    UploadTooLargeError,
)
from backend.api.schemas.datasets import DatasetResponse
from backend.api.storage.local import LocalStorage
from backend.ingestion.exceptions import (
    DatasetFileError,
    IngestionError,
)
from backend.ingestion.reader import read_csv

logger = logging.getLogger(__name__)


class DatasetService:
    """Manage uploaded CSV datasets."""

    def __init__(
        self,
        storage: LocalStorage | None = None,
    ) -> None:
        self.storage = (
            storage if storage is not None else LocalStorage(UPLOADS_DIRECTORY)
        )

    def upload(
        self,
        filename: str,
        stream: BinaryIO,
    ) -> DatasetResponse:
        """Store and validate an uploaded CSV dataset."""
        safe_filename = PurePosixPath(filename.replace("\\", "/")).name

        if (
            not safe_filename
            or "\x00" in safe_filename
            or len(safe_filename) > 255
            or PurePosixPath(safe_filename).suffix.lower() != ".csv"
        ):
            raise UnsupportedFileTypeError("Only CSV files are supported.")

        dataset_id = uuid4()
        self.storage.create_directory(dataset_id)
        dataset_path = self.storage.file_path(dataset_id, "dataset.csv")

        completed = False

        try:
            total_bytes = 0

            with dataset_path.open("xb") as destination:
                while chunk := stream.read(UPLOAD_CHUNK_SIZE_BYTES):
                    total_bytes += len(chunk)

                    if total_bytes > MAX_UPLOAD_SIZE_BYTES:
                        raise UploadTooLargeError(
                            "Dataset exceeds the maximum upload size."
                        )

                    destination.write(chunk)

            if total_bytes == 0:
                raise EmptyUploadError("Uploaded dataset is empty.")

            try:
                ingestion = read_csv(dataset_path)
            except DatasetFileError as exc:
                raise StorageError("Unable to read stored dataset.") from exc
            except IngestionError as exc:
                raise InvalidDatasetError(
                    "Uploaded file is not a valid CSV dataset."
                ) from exc

            metadata = asdict(ingestion.metadata)
            metadata["filename"] = safe_filename

            response = DatasetResponse(
                dataset_id=dataset_id,
                uploaded_at=datetime.now(UTC),
                **metadata,
            )

            self.storage.write_text(
                self.storage.file_path(dataset_id, "metadata.json"),
                response.model_dump_json(indent=2) + "\n",
            )

            completed = True
            return response

        except OSError as exc:
            raise StorageError("Unable to store uploaded dataset.") from exc

        finally:
            if not completed:
                self.storage.remove_directory(dataset_id)

    def get(self, dataset_id: UUID) -> DatasetResponse:
        """Retrieve metadata for an uploaded dataset."""

        metadata_path = self.storage.file_path(dataset_id, "metadata.json")

        try:
            content = metadata_path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise DatasetNotFoundError("Dataset not found.") from exc
        except (OSError, UnicodeError) as exc:
            raise StorageError("Unable to read dataset metadata.") from exc

        try:
            metadata = DatasetResponse.model_validate_json(content)
        except ValidationError as exc:
            raise StorageError("Stored dataset metadata is invalid.") from exc

        if metadata.dataset_id != dataset_id:
            raise StorageError("Stored dataset identifier does not match.")

        if not self.storage.file_path(dataset_id, "dataset.csv").is_file():
            raise StorageError("Stored dataset file is unavailable.")

        return metadata

    def verify_integrity(
        self,
        dataset: DatasetResponse,
    ) -> Path:
        """Verify the stored dataset against its recorded SHA-256."""
        path = self.storage.file_path(
            dataset.dataset_id,
            "dataset.csv",
        )

        try:
            with path.open("rb") as stream:
                checksum = hashlib.file_digest(
                    stream,
                    "sha256",
                ).hexdigest()

        except OSError as exc:
            raise StorageError("Unable to verify stored dataset integrity.") from exc

        if checksum != dataset.sha256:
            logger.error(
                "Dataset integrity verification failed: %s",
                dataset.dataset_id,
            )

            raise DatasetIntegrityError("Stored dataset integrity verification failed.")

        return path
