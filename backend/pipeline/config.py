"""Configuration loading and validation for pipeline orchestration."""

import json
from pathlib import Path

from backend.pipeline.exceptions import (
    PipelineConfigurationError,
    UnknownStageError,
)
from backend.pipeline.models import (
    InputConfig,
    OutputConfig,
    PipelineConfig,
    StageConfig,
)

SUPPORTED_STAGES = frozenset({"profiling", "cleansing", "deduplication", "validation"})

RULE_BASED_STAGES = frozenset({"cleansing", "deduplication", "validation"})


def _validate_fields(
    data: object,
    allowed: set[str],
    required: set[str],
    context: str,
) -> dict:
    """Validate the structure and fields of a configuration object."""
    if not isinstance(data, dict):
        raise PipelineConfigurationError(f"{context} must be an object.")

    if any(not isinstance(key, str) for key in data):
        raise PipelineConfigurationError(f"{context} keys must be strings.")

    unknown = set(data) - allowed
    missing = required - set(data)

    if unknown:
        raise PipelineConfigurationError(
            f"Unknown fields in {context}: {sorted(unknown)}."
        )

    if missing:
        raise PipelineConfigurationError(
            f"Missing fields in {context}: {sorted(missing)}."
        )

    return data


def _require_string(value: object, field: str) -> str:
    """Require a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise PipelineConfigurationError(f"{field} must be a non-empty string.")

    return value


def _require_bool(value: object, field: str) -> bool:
    """Require a strict Boolean value."""
    if not isinstance(value, bool):
        raise PipelineConfigurationError(f"{field} must be a Boolean.")

    return value


def _require_path(value: object, field: str) -> Path:
    """Convert a configured path into a Path object."""
    path = _require_string(value, field)

    if "\x00" in path:
        raise PipelineConfigurationError(f"{field} contains a null character.")

    return Path(path)


def _parse_input(data: object) -> InputConfig:
    """Parse source dataset configuration."""
    data = _validate_fields(
        data,
        allowed={"path", "encoding", "delimiter"},
        required={"path"},
        context="input",
    )

    encoding = _require_string(
        data.get("encoding", "utf-8-sig"),
        "input.encoding",
    )

    delimiter = data.get("delimiter", ",")

    if (
        not isinstance(delimiter, str)
        or len(delimiter) != 1
        or delimiter in ("\r", "\n", "\x00", '"')
    ):
        raise PipelineConfigurationError("Invalid input delimiter.")

    return InputConfig(
        path=_require_path(data["path"], "input.path"),
        encoding=encoding,
        delimiter=delimiter,
    )


def _parse_stage(data: object, index: int) -> StageConfig:
    """Parse an individual pipeline stage."""
    context = f"stages[{index}]"

    data = _validate_fields(
        data,
        allowed={
            "stage",
            "name",
            "enabled",
            "config",
            "top_n",
            "on_violation",
        },
        required={"stage"},
        context=context,
    )

    stage = _require_string(
        data["stage"],
        f"{context}.stage",
    )

    if stage not in SUPPORTED_STAGES:
        raise UnknownStageError(f"Unsupported pipeline stage: {stage!r}.")

    name = _require_string(
        data.get("name", stage),
        f"{context}.name",
    )

    enabled = _require_bool(
        data.get("enabled", True),
        f"{context}.enabled",
    )

    config_path = None

    if "config" in data:
        config_path = _require_path(
            data["config"],
            f"{context}.config",
        )

    if enabled and stage in RULE_BASED_STAGES:
        if config_path is None:
            raise PipelineConfigurationError(
                f"{context} requires a rule configuration."
            )

    if stage == "profiling" and config_path is not None:
        raise PipelineConfigurationError(
            f"{context} does not support a rule configuration."
        )

    top_n = data.get("top_n", 10)

    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n < 0:
        raise PipelineConfigurationError(
            f"{context}.top_n must be a non-negative integer."
        )

    if stage != "profiling" and "top_n" in data:
        raise PipelineConfigurationError(
            f"{context}.top_n is only supported by profiling."
        )

    policy = data.get("on_violation", "continue")

    if not isinstance(policy, str) or policy not in (
        "continue",
        "fail",
    ):
        raise PipelineConfigurationError(
            f"{context}.on_violation must be 'continue' or 'fail'."
        )

    if stage != "validation" and "on_violation" in data:
        raise PipelineConfigurationError(
            f"{context}.on_violation is only supported by validation."
        )

    return StageConfig(
        stage=stage,
        name=name,
        enabled=enabled,
        config=config_path,
        top_n=top_n,
        on_violation=policy,
    )


def _parse_output(data: object) -> OutputConfig:
    """Parse pipeline output configuration."""
    data = _validate_fields(
        data,
        allowed={
            "directory",
            "export_dataset",
            "export_report",
            "include_audit",
        },
        required={"directory"},
        context="output",
    )

    return OutputConfig(
        directory=_require_path(
            data["directory"],
            "output.directory",
        ),
        export_dataset=_require_bool(
            data.get("export_dataset", True),
            "output.export_dataset",
        ),
        export_report=_require_bool(
            data.get("export_report", True),
            "output.export_report",
        ),
        include_audit=_require_bool(
            data.get("include_audit", False),
            "output.include_audit",
        ),
    )


def parse_config(data: dict) -> PipelineConfig:
    """Parse and validate a pipeline configuration."""
    data = _validate_fields(
        data,
        allowed={"name", "input", "stages", "output"},
        required={"name", "input", "stages", "output"},
        context="pipeline",
    )

    name = _require_string(data["name"], "pipeline.name")
    input_config = _parse_input(data["input"])
    output_config = _parse_output(data["output"])

    raw_stages = data["stages"]

    if not isinstance(raw_stages, list):
        raise PipelineConfigurationError("Pipeline stages must be a list.")

    stages = tuple(_parse_stage(stage, index) for index, stage in enumerate(raw_stages))

    names = [stage.name for stage in stages]

    if len(names) != len(set(names)):
        raise PipelineConfigurationError("Pipeline stage names must be unique.")

    return PipelineConfig(
        name=name,
        input=input_config,
        stages=stages,
        output=output_config,
    )


def load_config(file_path: str | Path) -> PipelineConfig:
    """Load a pipeline configuration from a JSON file."""
    path = Path(file_path)

    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PipelineConfigurationError(
            f"Unable to load pipeline configuration: {path.name}."
        ) from exc

    return parse_config(data)


def _path_value(value: object, field: str) -> str:
    """Validate and serialize a configured Path."""
    if not isinstance(value, Path):
        raise PipelineConfigurationError(f"{field} must be a Path instance.")

    return str(value)


def validate_config(config: PipelineConfig) -> PipelineConfig:
    """Validate a directly constructed pipeline configuration."""

    if not isinstance(config, PipelineConfig):
        raise PipelineConfigurationError("Expected a PipelineConfig instance.")

    if not isinstance(config.input, InputConfig):
        raise PipelineConfigurationError("Expected an InputConfig instance.")

    if not isinstance(config.output, OutputConfig):
        raise PipelineConfigurationError("Expected an OutputConfig instance.")

    if not isinstance(config.stages, tuple):
        raise PipelineConfigurationError("Pipeline stages must be a tuple.")

    stages = []

    for index, stage in enumerate(config.stages):
        if not isinstance(stage, StageConfig):
            raise PipelineConfigurationError(
                f"stages[{index}] must be a StageConfig instance."
            )

        data = {
            "stage": stage.stage,
            "name": stage.name,
            "enabled": stage.enabled,
        }

        if stage.config is not None:
            data["config"] = _path_value(
                stage.config,
                f"stages[{index}].config",
            )

        if (
            stage.stage == "profiling"
            or type(stage.top_n) is not int
            or stage.top_n != 10
        ):
            data["top_n"] = stage.top_n

        if stage.stage == "validation" or stage.on_violation != "continue":
            data["on_violation"] = stage.on_violation

        stages.append(data)

    return parse_config(
        {
            "name": config.name,
            "input": {
                "path": _path_value(
                    config.input.path,
                    "input.path",
                ),
                "encoding": config.input.encoding,
                "delimiter": config.input.delimiter,
            },
            "stages": stages,
            "output": {
                "directory": _path_value(
                    config.output.directory,
                    "output.directory",
                ),
                "export_dataset": config.output.export_dataset,
                "export_report": config.output.export_report,
                "include_audit": config.output.include_audit,
            },
        }
    )
