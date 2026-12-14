"""Tests for DataDuck dataset endpoints."""

import asyncio
import hashlib
from uuid import uuid4

import pytest

from backend.api.config import MAX_UPLOAD_SIZE_BYTES


def test_dataset_lifecycle(client_factory, storage_paths, sample_csv):
    """Upload, persist and retrieve a dataset."""

    async def run():
        async with client_factory() as client:
            response = await client.post(
                "/api/v1/datasets",
                files={
                    "file": (
                        "customers.csv",
                        sample_csv,
                        "text/csv",
                    )
                },
            )

            assert response.status_code == 201, response.text

            metadata = response.json()
            dataset_id = metadata["dataset_id"]

            assert metadata["filename"] == "customers.csv"
            assert metadata["row_count"] == 2
            assert metadata["column_count"] == 3
            assert metadata["file_size_bytes"] == len(sample_csv)
            assert metadata["encoding"] == "utf-8-sig"
            assert metadata["delimiter"] == ","
            assert metadata["columns"] == [
                "customer_id",
                "first_name",
                "email",
            ]
            assert metadata["sha256"] == hashlib.sha256(sample_csv).hexdigest()

            directory = storage_paths["uploads"] / dataset_id

            assert (directory / "dataset.csv").read_bytes() == sample_csv
            assert (directory / "metadata.json").is_file()

            response = await client.get(f"/api/v1/datasets/{dataset_id}")

            assert response.status_code == 200
            assert response.json() == metadata

    asyncio.run(run())


@pytest.mark.parametrize(
    ("filename", "content", "expected_status", "expected_detail"),
    [
        (
            "customers.txt",
            b"id,name\n1,Alice\n",
            415,
            "Only CSV files are supported.",
        ),
        (
            "empty.csv",
            b"",
            400,
            "Uploaded dataset is empty.",
        ),
        (
            "invalid.csv",
            b"id,name\n1,Alice,extra\n",
            422,
            "Uploaded file is not a valid CSV dataset.",
        ),
    ],
)
def test_rejected_upload(
    client_factory,
    storage_paths,
    filename,
    content,
    expected_status,
    expected_detail,
):
    """Reject invalid uploads without leaving stored artifacts."""

    async def run():
        async with client_factory() as client:
            response = await client.post(
                "/api/v1/datasets",
                files={"file": (filename, content, "text/csv")},
            )

            assert response.status_code == expected_status
            assert response.json() == {"detail": expected_detail}
            assert not list(storage_paths["uploads"].iterdir())

    asyncio.run(run())


def test_oversized_dataset(client_factory, storage_paths):
    """Reject a CSV exceeding the configured upload limit."""
    content = b"x" * (MAX_UPLOAD_SIZE_BYTES + 1)

    async def run():
        async with client_factory() as client:
            response = await client.post(
                "/api/v1/datasets",
                files={"file": ("large.csv", content, "text/csv")},
            )

            assert response.status_code == 413
            assert response.json() == {
                "detail": "Dataset exceeds the maximum upload size."
            }
            assert not list(storage_paths["uploads"].iterdir())

    asyncio.run(run())


def test_dataset_not_found(client_factory):
    """Return a standardized response for an unknown dataset."""

    async def run():
        async with client_factory() as client:
            response = await client.get(f"/api/v1/datasets/{uuid4()}")

            assert response.status_code == 404
            assert response.json() == {"detail": "Dataset not found."}

    asyncio.run(run())


def test_invalid_dataset_identifier(client_factory):
    """Reject malformed dataset identifiers."""

    async def run():
        async with client_factory() as client:
            response = await client.get("/api/v1/datasets/invalid-uuid")

            assert response.status_code == 422
            assert response.json() == {"detail": "Request validation failed."}

    asyncio.run(run())
