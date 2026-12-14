"""Tests for DataDuck system endpoints."""

import asyncio

from backend.api.config import (
    APP_NAME,
    APP_VERSION,
    MAX_UPLOAD_SIZE_BYTES,
)


def test_health(client_factory):
    """Liveness returns a successful response."""

    async def run():
        async with client_factory() as client:
            response = await client.get("/health")

            assert response.status_code == 200
            assert response.json() == {"status": "ok"}

    asyncio.run(run())


def test_readiness(client_factory):
    """Readiness verifies required application resources."""

    async def run():
        async with client_factory() as client:
            response = await client.get("/ready")

            assert response.status_code == 200

            result = response.json()

            assert result["status"] == "ready"
            assert len(result["checks"]) == 8
            assert all(result["checks"].values())

    asyncio.run(run())


def test_readiness_dependency_failure(client_factory, monkeypatch):
    """Unavailable storage affects readiness but not liveness."""
    monkeypatch.setattr(
        "backend.api.routes.health.storage_writable",
        lambda directory: False,
    )

    async def run():
        async with client_factory() as client:
            response = await client.get("/ready")

            assert response.status_code == 503
            assert response.json()["status"] == "not_ready"

            response = await client.get("/health")

            assert response.status_code == 200
            assert response.json() == {"status": "ok"}

    asyncio.run(run())


def test_application_info(client_factory):
    """Application information exposes supported capabilities."""

    async def run():
        async with client_factory() as client:
            response = await client.get("/api/v1/info")

            assert response.status_code == 200

            result = response.json()

            assert result["name"] == APP_NAME
            assert result["version"] == APP_VERSION
            assert result["api_version"] == "v1"
            assert result["supported_formats"] == ["csv"]
            assert set(result["supported_stages"]) == {
                "profiling",
                "cleansing",
                "deduplication",
                "validation",
            }
            assert result["max_upload_size_bytes"] == MAX_UPLOAD_SIZE_BYTES

    asyncio.run(run())


def test_startup_storage_initialization(api_app, storage_paths):
    """Application startup creates missing storage directories."""
    for name in ("executions", "processed", "uploads"):
        storage_paths[name].rmdir()

    async def run():
        async with api_app.router.lifespan_context(api_app):
            assert all(directory.is_dir() for directory in storage_paths.values())

    asyncio.run(run())
