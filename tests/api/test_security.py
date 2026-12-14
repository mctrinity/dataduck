"""Tests for DataDuck API security and error handling."""

import asyncio
from uuid import uuid4

from backend.api.config import MAX_REQUEST_SIZE_BYTES


def test_tampered_dataset(client_factory, storage_paths, sample_csv):
    """Reject execution when an uploaded dataset is modified."""

    async def run():
        async with client_factory() as client:
            upload = await client.post(
                "/api/v1/datasets",
                files={
                    "file": (
                        "customers.csv",
                        sample_csv,
                        "text/csv",
                    )
                },
            )

            assert upload.status_code == 201

            dataset_id = upload.json()["dataset_id"]

            source = storage_paths["uploads"] / dataset_id / "dataset.csv"

            source.write_bytes(sample_csv + b"003,Modified,modified@example.com\n")

            response = await client.post(
                "/api/v1/executions",
                json={
                    "dataset_id": dataset_id,
                    "pipeline_id": "customer_pipeline",
                },
            )

            assert response.status_code == 500
            assert response.json() == {
                "detail": "Stored dataset integrity verification failed."
            }

            assert not list(storage_paths["executions"].iterdir())

    asyncio.run(run())


def test_request_size_limit(client_factory, storage_paths):
    """Reject HTTP requests exceeding the middleware limit."""

    content = b"x" * (MAX_REQUEST_SIZE_BYTES + 1)

    async def run():
        async with client_factory() as client:
            response = await client.post(
                "/api/v1/datasets",
                content=content,
                headers={"Content-Type": "application/octet-stream"},
            )

            assert response.status_code == 413
            assert response.json() == {
                "detail": "Request body exceeds the maximum allowed size."
            }

            assert not list(storage_paths["uploads"].iterdir())

    asyncio.run(run())


def test_invalid_execution_request(client_factory):
    """Reject invalid identifiers and unauthorized request fields."""

    async def run():
        async with client_factory() as client:
            payloads = [
                {
                    "dataset_id": "invalid-uuid",
                    "pipeline_id": "customer_pipeline",
                },
                {
                    "dataset_id": str(uuid4()),
                    "pipeline_id": "../../private/config",
                },
                {
                    "dataset_id": str(uuid4()),
                    "pipeline_id": "customer_pipeline",
                    "output_directory": "/private",
                },
            ]

            for payload in payloads:
                response = await client.post(
                    "/api/v1/executions",
                    json=payload,
                )

                assert response.status_code == 422
                assert response.json() == {"detail": "Request validation failed."}

    asyncio.run(run())


def test_unknown_endpoint(client_factory):
    """Return a standardized error for unknown routes."""

    async def run():
        async with client_factory() as client:
            response = await client.get("/api/v1/unknown-endpoint")

            assert response.status_code == 404
            assert response.json() == {"detail": "Not Found"}

    asyncio.run(run())


def test_unexpected_error_sanitization(api_app, client_factory):
    """Prevent internal exception details from reaching clients."""

    @api_app.get("/__test/unexpected-error")
    def unexpected_error():
        raise RuntimeError("Sensitive internal diagnostic information.")

    async def run():
        async with client_factory() as client:
            response = await client.get("/__test/unexpected-error")

            assert response.status_code == 500
            assert response.json() == {"detail": "Internal server error."}

            assert "Sensitive" not in response.text
            assert "RuntimeError" not in response.text

    asyncio.run(run())
