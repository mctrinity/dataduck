"""Tests for DataDuck pipeline execution endpoints."""

import asyncio
import csv
import io
import json
from uuid import uuid4

import pytest


@pytest.fixture
def execution_pipeline(tmp_path, monkeypatch):
    """Provide an isolated pipeline configuration."""
    config_path = tmp_path / "test_pipeline.json"

    config = {
        "name": "test_data_pipeline",
        "input": {
            "path": "unused.csv",
            "encoding": "utf-8-sig",
            "delimiter": ",",
        },
        "stages": [
            {
                "stage": "profiling",
                "name": "initial_profiling",
                "top_n": 5,
            }
        ],
        "output": {
            "directory": "unused",
            "export_dataset": True,
            "export_report": True,
            "include_audit": False,
        },
    }

    config_path.write_text(
        json.dumps(config),
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "backend.api.services.pipeline_service.APPROVED_PIPELINES",
        {"test_pipeline": config_path},
    )

    return "test_pipeline"


def test_pipeline_discovery(client_factory, execution_pipeline):
    """Expose only approved pipeline configurations."""

    async def run():
        async with client_factory() as client:
            response = await client.get("/api/v1/pipelines")

            assert response.status_code == 200
            assert response.json() == [
                {
                    "pipeline_id": execution_pipeline,
                    "name": "test_data_pipeline",
                    "stages": ["profiling"],
                }
            ]

    asyncio.run(run())


def test_execution_lifecycle(
    client_factory,
    storage_paths,
    sample_csv,
    execution_pipeline,
):
    """Execute, persist, retrieve and download pipeline results."""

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

            assert upload.status_code == 201, upload.text

            dataset_id = upload.json()["dataset_id"]

            response = await client.post(
                "/api/v1/executions",
                json={
                    "dataset_id": dataset_id,
                    "pipeline_id": execution_pipeline,
                },
            )

            assert response.status_code == 201, response.text

            result = response.json()
            execution_id = result["execution_id"]

            assert result["dataset_id"] == dataset_id
            assert result["pipeline_id"] == execution_pipeline
            assert result["status"] == "completed"
            assert result["is_successful"] is True
            assert result["has_violations"] is False
            assert result["dataset_available"] is True
            assert result["report_available"] is True
            assert result["error"] is None

            statistics = result["statistics"]

            assert statistics["original_records"] == 2
            assert statistics["final_records"] == 2
            assert statistics["column_count"] == 3
            assert statistics["stages_completed"] == 1
            assert statistics["stages_failed"] == 0

            directory = storage_paths["executions"] / execution_id

            assert (directory / "metadata.json").is_file()
            assert (directory / "report.json").is_file()
            assert (directory / "dataset.csv").is_file()

            response = await client.get(f"/api/v1/executions/{execution_id}")

            assert response.status_code == 200
            assert response.json() == result

            report = await client.get(f"/api/v1/executions/{execution_id}/report")

            assert report.status_code == 200
            assert report.headers["content-type"].startswith("application/json")
            assert (
                f"{execution_id}-report.json" in report.headers["content-disposition"]
            )
            assert report.content == (directory / "report.json").read_bytes()

            report_data = report.json()

            assert report_data["execution_id"] == execution_id
            assert report_data["status"] == "completed"
            assert report_data["statistics"] == statistics

            dataset = await client.get(f"/api/v1/executions/{execution_id}/dataset")

            assert dataset.status_code == 200
            assert dataset.headers["content-type"].startswith("text/csv")
            assert (
                f"{execution_id}-dataset.csv" in dataset.headers["content-disposition"]
            )
            assert dataset.content == (directory / "dataset.csv").read_bytes()

            original_rows = list(
                csv.DictReader(io.StringIO(sample_csv.decode("utf-8-sig")))
            )

            processed_rows = list(
                csv.DictReader(io.StringIO(dataset.content.decode("utf-8-sig")))
            )

            assert processed_rows == original_rows

            source = storage_paths["uploads"] / dataset_id / "dataset.csv"

            assert source.read_bytes() == sample_csv

    asyncio.run(run())


def test_unapproved_pipeline(client_factory):
    """Reject pipeline identifiers outside the approved list."""

    async def run():
        async with client_factory() as client:
            response = await client.post(
                "/api/v1/executions",
                json={
                    "dataset_id": str(uuid4()),
                    "pipeline_id": "unauthorized_pipeline",
                },
            )

            assert response.status_code == 404
            assert response.json() == {"detail": "Requested pipeline is not available."}

    asyncio.run(run())


def test_execution_not_found(client_factory):
    """Return a standardized error for unknown executions."""

    async def run():
        async with client_factory() as client:
            response = await client.get(f"/api/v1/executions/{uuid4()}")

            assert response.status_code == 404
            assert response.json() == {"detail": "Pipeline execution not found."}

    asyncio.run(run())
