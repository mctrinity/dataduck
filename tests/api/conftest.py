"""Shared fixtures for DataDuck API tests."""

import httpx
import pytest

from backend.api.main import create_app
from backend.api.routes import datasets, executions, health, pipelines
from backend.api.services.dataset_service import DatasetService
from backend.api.services.pipeline_service import PipelineService
from backend.api.storage.local import LocalStorage


@pytest.fixture
def storage_paths(tmp_path):
    """Provide isolated storage directories for each test."""
    uploads = tmp_path / "uploads"
    processed = tmp_path / "processed"
    execution_directory = processed / "api"

    for directory in (uploads, processed, execution_directory):
        directory.mkdir(parents=True, exist_ok=True)

    return {
        "uploads": uploads,
        "processed": processed,
        "executions": execution_directory,
    }


@pytest.fixture
def api_app(monkeypatch, storage_paths):
    """Create an API application with isolated local storage."""
    dataset_service = DatasetService(storage=LocalStorage(storage_paths["uploads"]))

    pipeline_service = PipelineService(
        dataset_service=dataset_service,
        storage=LocalStorage(storage_paths["executions"]),
    )

    monkeypatch.setattr(datasets, "service", dataset_service)
    monkeypatch.setattr(executions, "service", pipeline_service)
    monkeypatch.setattr(pipelines, "service", pipeline_service)

    monkeypatch.setattr(health, "UPLOADS_DIRECTORY", storage_paths["uploads"])
    monkeypatch.setattr(health, "PROCESSED_DIRECTORY", storage_paths["processed"])
    monkeypatch.setattr(health, "EXECUTIONS_DIRECTORY", storage_paths["executions"])

    monkeypatch.setattr(
        "backend.api.main.UPLOADS_DIRECTORY",
        storage_paths["uploads"],
    )
    monkeypatch.setattr(
        "backend.api.main.PROCESSED_DIRECTORY",
        storage_paths["processed"],
    )
    monkeypatch.setattr(
        "backend.api.main.EXECUTIONS_DIRECTORY",
        storage_paths["executions"],
    )

    return create_app()


@pytest.fixture
def client_factory(api_app):
    """Provide an HTTP client without a running web server."""

    def create_client():
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(
                app=api_app,
                raise_app_exceptions=False,
            ),
            base_url="http://testserver",
        )

    return create_client


@pytest.fixture
def sample_csv():
    """Provide a small synthetic CSV dataset."""
    return (
        b"customer_id,first_name,email\n"
        b"001,Alice,alice@example.com\n"
        b"002,Bob,bob@example.com\n"
    )
