"""Local filesystem storage for DataDuck datasets."""

import logging
import shutil
from pathlib import Path
from uuid import UUID, uuid4

from backend.api.exceptions import StorageError

logger = logging.getLogger(__name__)


class LocalStorage:
    """Manage UUID-based local storage directories."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def validate_path(self, path: Path) -> Path:
        """Validate that a path remains within the storage root."""
        try:
            if not path.is_absolute():
                raise StorageError("Storage path must be absolute.")

            if not path.is_relative_to(self.root):
                raise StorageError("Path is outside the storage root.")

            if path.resolve() != path:
                raise StorageError("Invalid storage path.")

        except (OSError, RuntimeError) as exc:
            raise StorageError("Unable to validate storage path.") from exc

        return path

    def directory(self, identifier: UUID) -> Path:
        """Resolve a server-controlled storage directory."""
        if not isinstance(identifier, UUID):
            raise StorageError("Invalid storage identifier.")

        return self.validate_path(self.root / str(identifier))

    def file_path(
        self,
        identifier: UUID,
        filename: str,
    ) -> Path:
        """Resolve a permitted storage artifact."""
        allowed_filenames = {
            "dataset.csv",
            "metadata.json",
            "report.json",
        }

        if filename not in allowed_filenames:
            raise StorageError("Invalid storage filename.")

        return self.validate_path(self.directory(identifier) / filename)

    def create_directory(self, identifier: UUID) -> Path:
        """Create a new storage directory."""
        directory = self.directory(identifier)

        try:
            directory.mkdir(parents=True, exist_ok=False)
        except OSError as exc:
            raise StorageError("Unable to create storage directory.") from exc

        return directory

    def remove_directory(self, identifier: UUID) -> None:
        """Remove an incomplete storage directory."""
        try:
            directory = self.directory(identifier)
            shutil.rmtree(directory)

        except FileNotFoundError:
            pass

        except (OSError, StorageError):
            logger.warning(
                "Unable to clean up storage directory: %s",
                identifier,
            )

    def write_text(self, path: Path, content: str) -> None:
        """Write metadata using an atomic rename."""
        path = self.validate_path(path)

        temporary = self.validate_path(
            path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        )

        created = False

        try:
            with temporary.open("x", encoding="utf-8") as stream:
                created = True
                stream.write(content)

            temporary.replace(path)

        except OSError as exc:
            raise StorageError("Unable to write storage metadata.") from exc

        finally:
            if created:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    logger.warning("Unable to remove temporary metadata file.")
