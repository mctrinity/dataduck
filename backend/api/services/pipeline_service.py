"""Pipeline discovery, execution, and result retrieval services."""

from dataclasses import asdict, replace
from pathlib import Path
from uuid import UUID

from pydantic import ValidationError

from backend.api.config import (
    APPROVED_PIPELINES,
    EXECUTIONS_DIRECTORY,
    PROJECT_ROOT,
)
from backend.api.exceptions import (
    ArtifactNotFoundError,
    ExecutionNotFoundError,
    PipelineNotFoundError,
    PipelineServiceError,
    StorageError,
)
from backend.api.schemas.executions import (
    ExecutionRequest,
    ExecutionResponse,
    ExecutionStatisticsResponse,
)
from backend.api.schemas.pipelines import PipelineResponse
from backend.api.services.dataset_service import DatasetService
from backend.api.storage.local import LocalStorage
from backend.pipeline import (
    PipelineConfig,
    PipelineError,
    load_config,
    run_pipeline,
)


class PipelineService:
    """Manage approved pipeline configurations and executions."""

    def __init__(
        self,
        dataset_service: DatasetService | None = None,
        storage: LocalStorage | None = None,
    ) -> None:
        self.dataset_service = (
            dataset_service if dataset_service is not None else DatasetService()
        )

        self.storage = (
            storage if storage is not None else LocalStorage(EXECUTIONS_DIRECTORY)
        )

    def _load_pipeline(
        self,
        pipeline_id: str,
    ) -> PipelineConfig:
        """Load an approved pipeline configuration."""
        config_path = APPROVED_PIPELINES.get(pipeline_id)

        if config_path is None:
            raise PipelineNotFoundError("Requested pipeline is not available.")

        try:
            return load_config(config_path)
        except PipelineError as exc:
            raise PipelineServiceError(
                "Unable to load pipeline configuration."
            ) from exc

    def list_pipelines(self) -> list[PipelineResponse]:
        """Return available approved pipelines."""
        pipelines = []

        for pipeline_id in sorted(APPROVED_PIPELINES):
            config = self._load_pipeline(pipeline_id)

            pipelines.append(
                PipelineResponse(
                    pipeline_id=pipeline_id,
                    name=config.name,
                    stages=[stage.stage for stage in config.stages if stage.enabled],
                )
            )

        return pipelines

    def execute(
        self,
        request: ExecutionRequest,
    ) -> ExecutionResponse:
        """Execute an approved pipeline against an uploaded dataset."""
        config = self._load_pipeline(request.pipeline_id)

        dataset = self.dataset_service.get(request.dataset_id)

        dataset_path = self.dataset_service.verify_integrity(dataset)

        stages = tuple(
            replace(
                stage,
                config=(
                    (PROJECT_ROOT / stage.config).resolve()
                    if stage.config is not None
                    else None
                ),
            )
            for stage in config.stages
        )

        execution_config = replace(
            config,
            input=replace(
                config.input,
                path=dataset_path,
                encoding=dataset.encoding,
                delimiter=dataset.delimiter,
            ),
            stages=stages,
            output=replace(
                config.output,
                directory=self.storage.root,
                export_dataset=True,
                export_report=True,
                include_audit=False,
            ),
        )

        try:
            result = run_pipeline(execution_config)
        except PipelineError as exc:
            raise PipelineServiceError("Unable to execute pipeline.") from exc

        execution_id = UUID(result.execution_id)

        if (
            result.report_path != self.storage.file_path(execution_id, "report.json")
            or not result.report_path.is_file()
        ):
            raise PipelineServiceError("Pipeline execution report is unavailable.")

        dataset_available = (
            result.dataset_path == self.storage.file_path(execution_id, "dataset.csv")
            and result.dataset_path.is_file()
        )

        if result.is_successful and not dataset_available:
            raise PipelineServiceError("Processed dataset is unavailable.")

        statistics = ExecutionStatisticsResponse(
            **asdict(result.statistics),
            stages_pending=sum(stage.status == "pending" for stage in result.stages),
            removed_records=result.statistics.removed_records,
            removal_percentage=result.statistics.removal_percentage,
        )

        response = ExecutionResponse(
            execution_id=execution_id,
            dataset_id=request.dataset_id,
            pipeline_id=request.pipeline_id,
            pipeline_name=result.pipeline_name,
            status=result.status,
            started_at=result.started_at,
            finished_at=result.finished_at,
            duration_seconds=result.duration_seconds,
            duration_scope="processing_excluding_output_export",
            is_successful=result.is_successful,
            has_violations=result.has_violations,
            statistics=statistics,
            dataset_available=dataset_available,
            report_available=True,
            error=result.error,
        )

        self.storage.write_text(
            self.storage.file_path(execution_id, "metadata.json"),
            response.model_dump_json(indent=2) + "\n",
        )

        return response

    def get(
        self,
        execution_id: UUID,
    ) -> ExecutionResponse:
        """Retrieve a previously recorded pipeline execution."""

        metadata_path = self.storage.file_path(execution_id, "metadata.json")

        try:
            content = metadata_path.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise ExecutionNotFoundError("Pipeline execution not found.") from exc
        except (OSError, UnicodeError) as exc:
            raise StorageError("Unable to read execution metadata.") from exc

        try:
            metadata = ExecutionResponse.model_validate_json(content)
        except ValidationError as exc:
            raise StorageError("Stored execution metadata is invalid.") from exc

        if metadata.execution_id != execution_id:
            raise StorageError("Stored execution identifier does not match.")

        return metadata.model_copy(
            update={
                "dataset_available": (
                    metadata.dataset_available
                    and (self.storage.file_path(execution_id, "dataset.csv")).is_file()
                ),
                "report_available": (
                    metadata.report_available
                    and (self.storage.file_path(execution_id, "report.json")).is_file()
                ),
            }
        )

    def get_report_path(
        self,
        execution_id: UUID,
    ) -> Path:
        """Return the report artifact for a recorded execution."""
        execution = self.get(execution_id)

        if not execution.report_available:
            raise ArtifactNotFoundError("Execution report is unavailable.")

        path = self.storage.file_path(execution_id, "report.json")

        if not path.is_file():
            raise ArtifactNotFoundError("Execution report is unavailable.")

        return path

    def get_dataset_path(
        self,
        execution_id: UUID,
    ) -> Path:
        """Return the processed dataset for a recorded execution."""
        execution = self.get(execution_id)

        if not execution.dataset_available:
            raise ArtifactNotFoundError("Processed dataset is unavailable.")

        path = self.storage.file_path(execution_id, "dataset.csv")

        if not path.is_file():
            raise ArtifactNotFoundError("Processed dataset is unavailable.")

        return path
