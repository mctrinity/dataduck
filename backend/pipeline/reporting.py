"""Output generation for completed pipeline executions."""

import json
import logging
from dataclasses import asdict, replace
from pathlib import Path
from uuid import UUID

from backend.pipeline.exceptions import PipelineOutputError
from backend.pipeline.models import OutputConfig, PipelineResult

REPORT_SCHEMA_VERSION = "1.0"

logger = logging.getLogger(__name__)


def _safe_unlink(path: Path) -> None:
    """Remove an artifact without masking the original failure."""
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.warning(
            "Unable to clean up pipeline artifact: %s",
            path.name,
        )


def build_report(result: PipelineResult) -> dict[str, object]:
    """Build a serializable pipeline execution report."""

    statistics = asdict(result.statistics)

    statistics["removed_records"] = result.statistics.removed_records

    statistics["removal_percentage"] = result.statistics.removal_percentage

    statistics["stages_pending"] = sum(
        stage.status == "pending" for stage in result.stages
    )

    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "execution_id": result.execution_id,
        "pipeline_name": result.pipeline_name,
        "status": result.status,
        "is_successful": result.is_successful,
        "has_violations": result.has_violations,
        "started_at": result.started_at,
        "finished_at": result.finished_at,
        "duration_seconds": result.duration_seconds,
        "duration_scope": "processing_excluding_output_export",
        "source": (asdict(result.metadata) if result.metadata is not None else None),
        "statistics": statistics,
        "stages": [asdict(stage) for stage in result.stages],
        "outputs": {
            "dataset": (
                result.dataset_path.name if result.dataset_path is not None else None
            ),
            "report": (
                result.report_path.name if result.report_path is not None else None
            ),
        },
        "error": result.error,
    }


def _execution_directory(
    result: PipelineResult,
    config: OutputConfig,
) -> Path:
    """Create a unique output directory for the execution."""

    try:
        execution_id = str(UUID(result.execution_id))

        directory = config.directory / execution_id

        directory.mkdir(
            parents=True,
            exist_ok=False,
        )

    except (OSError, ValueError, TypeError) as exc:
        raise PipelineOutputError(
            "Unable to create execution output directory."
        ) from exc

    return directory


def _write_dataset(
    result: PipelineResult,
    path: Path,
) -> None:
    """Export the processed dataset using an atomic rename."""

    if result.dataframe is None:
        raise PipelineOutputError("No processed dataset is available.")

    temporary = path.with_suffix(".csv.tmp")

    try:
        result.dataframe.to_csv(
            temporary,
            index=False,
            encoding="utf-8",
        )

        temporary.replace(path)

    except Exception as exc:
        raise PipelineOutputError("Unable to export processed dataset.") from exc

    finally:
        _safe_unlink(temporary)


def _write_report(
    result: PipelineResult,
    path: Path,
) -> None:
    """Export the execution report using an atomic rename."""

    temporary = path.with_suffix(".json.tmp")

    try:
        content = json.dumps(
            build_report(result),
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )

        temporary.write_text(
            content + "\n",
            encoding="utf-8",
        )

        temporary.replace(path)

    except Exception as exc:
        raise PipelineOutputError("Unable to export pipeline report.") from exc

    finally:
        _safe_unlink(temporary)


def export_outputs(
    result: PipelineResult,
    config: OutputConfig,
) -> PipelineResult:
    """Export configured pipeline artifacts."""

    export_dataset = config.export_dataset and result.is_successful

    if not export_dataset and not config.export_report:
        return result

    directory = _execution_directory(
        result,
        config,
    )

    dataset_path = None
    report_path = None

    try:
        if export_dataset:
            dataset_path = directory / "dataset.csv"

            _write_dataset(
                result,
                dataset_path,
            )

        if config.export_report:
            report_path = directory / "report.json"

        updated_result = replace(
            result,
            dataset_path=dataset_path,
            report_path=report_path,
        )

        if report_path is not None:
            _write_report(
                updated_result,
                report_path,
            )

        return updated_result

    except Exception as exc:
        if dataset_path is not None:
            _safe_unlink(dataset_path)

        if report_path is not None:
            _safe_unlink(report_path)

        try:
            directory.rmdir()
        except OSError:
            logger.warning("Unable to remove pipeline execution directory.")

        raise PipelineOutputError("Pipeline output generation failed.") from exc
