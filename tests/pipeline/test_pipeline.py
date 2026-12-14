"""Focused tests for DataDuck pipeline orchestration."""

import json
import logging
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

from backend.pipeline import (
    InputConfig,
    OutputConfig,
    PipelineConfig,
    StageConfig,
    run_pipeline,
)
from backend.pipeline.exceptions import (
    PipelineConfigurationError,
    PipelineOutputError,
)


@pytest.fixture
def pipeline_config(tmp_path):
    source = tmp_path / "source.csv"

    source.write_text(
        "customer_id,email\n"
        "DD000001,customer@example.com\n"
        "DD000002,invalid-email\n"
        "DD000001,customer@example.com\n",
        encoding="utf-8",
    )

    return PipelineConfig(
        name="test_pipeline",
        input=InputConfig(path=source),
        stages=(
            StageConfig(
                stage="profiling",
                name="initial_profiling",
            ),
        ),
        output=OutputConfig(
            directory=tmp_path / "output",
        ),
    )


@pytest.fixture
def validation_config(tmp_path):
    path = tmp_path / "validation.json"

    path.write_text(
        json.dumps(
            {
                "name": "test_validation",
                "rules": [
                    {
                        "column": "email",
                        "rule": "email",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    return path


def test_successful_pipeline(pipeline_config):
    original = pipeline_config.input.path.read_bytes()

    result = run_pipeline(pipeline_config)

    assert result.status == "completed"
    assert result.is_successful
    assert result.statistics.original_records == 3
    assert result.statistics.final_records == 3
    assert result.statistics.stages_completed == 1

    assert result.dataset_path.is_file()
    assert result.report_path.is_file()

    report = json.loads(result.report_path.read_text(encoding="utf-8"))

    assert report["execution_id"] == result.execution_id
    assert report["status"] == result.status
    assert report["duration_seconds"] == result.duration_seconds
    assert report["duration_scope"] == "processing_excluding_output_export"

    assert pipeline_config.input.path.read_bytes() == original


def test_disabled_stage(pipeline_config):
    config = replace(
        pipeline_config,
        stages=(
            replace(
                pipeline_config.stages[0],
                enabled=False,
            ),
        ),
    )

    result = run_pipeline(config)

    assert result.status == "completed"
    assert result.stages[0].status == "skipped"
    assert result.statistics.stages_skipped == 1
    assert result.statistics.stages_completed == 0


def test_invalid_configuration(pipeline_config):
    config = replace(
        pipeline_config,
        name="",
    )

    with pytest.raises(PipelineConfigurationError):
        run_pipeline(config)

    assert not config.output.directory.exists()


def test_missing_source(pipeline_config):
    pipeline_config.input.path.unlink()

    with pytest.raises(PipelineConfigurationError):
        run_pipeline(pipeline_config)

    assert not pipeline_config.output.directory.exists()


@pytest.mark.parametrize(
    ("policy", "expected_status", "next_status"),
    [
        ("continue", "completed_with_violations", "completed"),
        ("fail", "failed", "pending"),
    ],
)
def test_validation_policy(
    pipeline_config,
    validation_config,
    policy,
    expected_status,
    next_status,
):
    config = replace(
        pipeline_config,
        stages=(
            StageConfig(
                stage="validation",
                name="validate_email",
                config=validation_config,
                on_violation=policy,
            ),
            pipeline_config.stages[0],
        ),
    )

    result = run_pipeline(config)

    assert result.status == expected_status
    assert result.has_violations
    assert result.statistics.validation_violations == 1
    assert result.stages[1].status == next_status
    assert result.report_path.is_file()

    if policy == "fail":
        assert not result.is_successful
        assert result.dataset_path is None
        assert result.statistics.stages_failed == 1
    else:
        assert result.is_successful
        assert result.dataset_path.is_file()


def test_technical_stage_failure(pipeline_config):
    config = replace(
        pipeline_config,
        stages=(
            pipeline_config.stages[0],
            StageConfig(
                stage="profiling",
                name="final_profiling",
            ),
        ),
    )

    with patch(
        "backend.pipeline.registry.profile",
        side_effect=RuntimeError("Simulated stage failure"),
    ):
        result = run_pipeline(config)

    assert result.status == "failed"
    assert result.stages[0].status == "failed"
    assert result.stages[1].status == "pending"
    assert result.dataset_path is None
    assert result.report_path.is_file()


def test_output_disabled(pipeline_config):
    config = replace(
        pipeline_config,
        output=replace(
            pipeline_config.output,
            export_dataset=False,
            export_report=False,
        ),
    )

    result = run_pipeline(config)

    assert result.is_successful
    assert result.dataset_path is None
    assert result.report_path is None
    assert not config.output.directory.exists()


def test_output_failure(pipeline_config, caplog):
    caplog.set_level(
        logging.INFO,
        logger="backend.pipeline.engine",
    )

    with patch(
        "backend.pipeline.reporting._write_report",
        side_effect=PipelineOutputError("Simulated output failure"),
    ):
        result = run_pipeline(pipeline_config)

    assert result.status == "failed"
    assert not result.is_successful
    assert result.dataset_path is None
    assert result.report_path is None
    assert not list(pipeline_config.output.directory.iterdir())

    completion_logs = [
        record.getMessage()
        for record in caplog.records
        if "finished with status" in record.getMessage()
        and "processing=" in record.getMessage()
    ]

    assert len(completion_logs) == 1
    assert "finished with status failed" in completion_logs[0]
    assert "total=" in completion_logs[0]


def test_output_and_cleanup_failure(pipeline_config, caplog):
    with (
        patch(
            "backend.pipeline.reporting._write_report",
            side_effect=PipelineOutputError("Simulated output failure"),
        ),
        patch.object(
            Path,
            "unlink",
            side_effect=PermissionError("Simulated cleanup failure"),
        ),
    ):
        result = run_pipeline(pipeline_config)

    assert result.status == "failed"
    assert result.error == "Pipeline output generation failed."
    assert result.dataset_path is None
    assert result.report_path is None
    assert "Unable to clean up pipeline artifact" in caplog.text


def test_report_privacy(pipeline_config):
    result = run_pipeline(pipeline_config)

    report = json.loads(result.report_path.read_text(encoding="utf-8"))

    columns = report["stages"][0]["details"]["columns"]

    for column in columns:
        assert "top_values" not in column
        assert "top_patterns" not in column
        assert "capitalization_distribution" not in column

    report_text = result.report_path.read_text(encoding="utf-8")

    assert "customer@example.com" not in report_text
    assert "invalid-email" not in report_text
