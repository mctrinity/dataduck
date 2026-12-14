"""Sequential execution engine for configurable data pipelines."""

import logging
from dataclasses import replace
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from backend.ingestion.reader import read_csv
from backend.pipeline.config import validate_config
from backend.pipeline.exceptions import (
    PipelineConfigurationError,
    PipelineOutputError,
)
from backend.pipeline.models import (
    PipelineConfig,
    PipelineResult,
    PipelineStatistics,
    StageResult,
)
from backend.pipeline.registry import get_stage_handler
from backend.pipeline.reporting import export_outputs

logger = logging.getLogger(__name__)


def _utc_now() -> str:
    """Return the current UTC timestamp."""
    return datetime.now(UTC).isoformat()


def _elapsed(start: float) -> float:
    """Return elapsed execution time in seconds."""
    return round(perf_counter() - start, 6)


def _preflight(config: PipelineConfig) -> None:
    """Check pipeline dependencies before execution."""

    if not isinstance(config, PipelineConfig):
        raise PipelineConfigurationError("Expected a PipelineConfig instance.")

    if not config.input.path.is_file():
        raise PipelineConfigurationError(
            "Source dataset does not exist or is not a file."
        )

    names = [stage.name for stage in config.stages]

    if len(names) != len(set(names)):
        raise PipelineConfigurationError("Pipeline stage names must be unique.")

    for stage in config.stages:
        get_stage_handler(stage.stage)

        if not stage.enabled:
            continue

        if stage.stage != "profiling":
            if stage.config is None:
                raise PipelineConfigurationError(
                    f"Stage {stage.name!r} requires a rule configuration."
                )

            if not stage.config.is_file():
                raise PipelineConfigurationError(
                    f"Rule configuration for {stage.name!r} "
                    "does not exist or is not a file."
                )

        if stage.stage == "validation":
            if stage.on_violation not in ("continue", "fail"):
                raise PipelineConfigurationError("Invalid validation violation policy.")


def run_pipeline(config: PipelineConfig) -> PipelineResult:
    """Execute configured pipeline stages sequentially."""

    config = validate_config(config)
    _preflight(config)

    execution_id = str(uuid4())
    started_at = _utc_now()
    execution_start = perf_counter()

    dataframe = None
    metadata = None

    original_records = 0
    validation_violations = 0

    stage_results: list[StageResult] = []

    status = "completed"
    error = None

    logger.info(
        "Pipeline execution started: %s",
        execution_id,
    )

    try:
        ingestion = read_csv(
            config.input.path,
            encoding=config.input.encoding,
            delimiter=config.input.delimiter,
        )

        dataframe = ingestion.dataframe
        metadata = ingestion.metadata
        original_records = len(dataframe)

    except Exception as exc:
        status = "failed"
        error = f"Ingestion failed: {type(exc).__name__}."

        logger.error(
            "Pipeline ingestion failed: %s",
            execution_id,
        )

    for index, stage in enumerate(config.stages):
        if not stage.enabled:
            stage_results.append(
                StageResult(
                    stage_index=index,
                    stage=stage.stage,
                    name=stage.name,
                    status="skipped",
                )
            )
            continue

        if status == "failed":
            stage_results.append(
                StageResult(
                    stage_index=index,
                    stage=stage.stage,
                    name=stage.name,
                    status="pending",
                )
            )
            continue

        stage_started_at = _utc_now()
        stage_start = perf_counter()

        input_records = len(dataframe)

        logger.info(
            "Pipeline %s: starting stage %s",
            execution_id,
            index,
        )

        try:
            handler = get_stage_handler(stage.stage)

            execution = handler(
                dataframe,
                stage,
                config.output.include_audit,
            )

            dataframe = execution.dataframe

            validation_violations += execution.validation_violations

            stage_status = "completed"
            stage_error = None

            if execution.validation_violations > 0:
                if stage.on_violation == "fail":
                    stage_status = "failed"
                    status = "failed"

                    stage_error = "Validation violations triggered the fail policy."

                    error = stage_error

                else:
                    stage_status = "completed_with_violations"
                    status = "completed_with_violations"

            stage_results.append(
                StageResult(
                    stage_index=index,
                    stage=stage.stage,
                    name=stage.name,
                    status=stage_status,
                    started_at=stage_started_at,
                    finished_at=_utc_now(),
                    duration_seconds=_elapsed(stage_start),
                    input_records=input_records,
                    output_records=len(dataframe),
                    statistics=execution.statistics,
                    details=execution.details,
                    error=stage_error,
                )
            )

            logger.info(
                "Pipeline %s: stage %s finished with status %s",
                execution_id,
                index,
                stage_status,
            )

        except Exception as exc:
            status = "failed"

            error = f"Stage {index} failed: {type(exc).__name__}."

            stage_results.append(
                StageResult(
                    stage_index=index,
                    stage=stage.stage,
                    name=stage.name,
                    status="failed",
                    started_at=stage_started_at,
                    finished_at=_utc_now(),
                    duration_seconds=_elapsed(stage_start),
                    input_records=input_records,
                    error=error,
                )
            )

            logger.error(
                "Pipeline %s: stage %s failed",
                execution_id,
                index,
            )

    statistics = PipelineStatistics(
        original_records=original_records,
        final_records=(len(dataframe) if dataframe is not None else 0),
        column_count=(len(dataframe.columns) if dataframe is not None else 0),
        stages_configured=len(config.stages),
        stages_completed=sum(
            stage.status
            in (
                "completed",
                "completed_with_violations",
            )
            for stage in stage_results
        ),
        stages_skipped=sum(stage.status == "skipped" for stage in stage_results),
        stages_failed=sum(stage.status == "failed" for stage in stage_results),
        validation_violations=validation_violations,
    )

    result = PipelineResult(
        execution_id=execution_id,
        pipeline_name=config.name,
        status=status,
        started_at=started_at,
        finished_at=_utc_now(),
        duration_seconds=_elapsed(execution_start),
        dataframe=dataframe,
        metadata=metadata,
        statistics=statistics,
        stages=tuple(stage_results),
        error=error,
    )

    try:
        result = export_outputs(
            result,
            config.output,
        )

    except PipelineOutputError:
        result = replace(
            result,
            status="failed",
            error="Pipeline output generation failed.",
        )

        logger.error(
            "Pipeline %s: output generation failed",
            execution_id,
        )

    logger.info(
        "Pipeline %s finished with status %s (processing=%.6fs, total=%.6fs)",
        execution_id,
        result.status,
        result.duration_seconds,
        _elapsed(execution_start),
    )

    return result
