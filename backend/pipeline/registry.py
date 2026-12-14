"""Stage adapters and registry for pipeline orchestration."""

from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from types import MappingProxyType

import pandas as pd

from backend.cleansing.config import load_config as load_cleansing_config
from backend.cleansing.engine import cleanse
from backend.deduplication.config import load_config as load_deduplication_config
from backend.deduplication.engine import deduplicate
from backend.pipeline.exceptions import (
    PipelineConfigurationError,
    UnknownStageError,
)
from backend.pipeline.models import StageConfig
from backend.profiling.profiler import profile
from backend.validation.config import load_config as load_validation_config
from backend.validation.engine import validate


@dataclass(frozen=True)
class StageExecution:
    """Standardized result returned by a pipeline stage adapter."""

    dataframe: pd.DataFrame
    statistics: dict[str, object] = field(default_factory=dict)
    details: dict[str, object] = field(default_factory=dict)
    validation_violations: int = 0


type StageHandler = Callable[
    [pd.DataFrame, StageConfig, bool],
    StageExecution,
]


def _require_config(stage: StageConfig) -> Path:
    """Require a rule configuration for a rule-based stage."""
    if stage.config is None:
        raise PipelineConfigurationError(
            f"Stage {stage.name!r} requires a rule configuration."
        )

    return stage.config


def _run_profiling(
    dataframe: pd.DataFrame,
    stage: StageConfig,
    include_audit: bool,
) -> StageExecution:
    """Execute dataset profiling."""

    result = profile(
        dataframe,
        top_n=stage.top_n,
    )

    columns = []

    for column in result.columns:
        column_details = asdict(column)

        if not include_audit:
            column_details.pop("top_values", None)
            column_details.pop("top_patterns", None)
            column_details.pop("capitalization_distribution", None)

        columns.append(column_details)

    return StageExecution(
        dataframe=dataframe,
        statistics=asdict(result.dataset),
        details={
            "columns": columns,
        },
    )


def _run_cleansing(
    dataframe: pd.DataFrame,
    stage: StageConfig,
    include_audit: bool,
) -> StageExecution:
    """Execute configured data cleansing rules."""

    config = load_cleansing_config(_require_config(stage))

    result = cleanse(dataframe, config)

    details = {
        "config_name": result.config_name,
        "rule_statistics": [asdict(item) for item in result.rule_statistics],
    }

    if include_audit:
        details["changes"] = [asdict(item) for item in result.changes]

    return StageExecution(
        dataframe=result.dataframe,
        statistics=asdict(result.statistics),
        details=details,
    )


def _run_deduplication(
    dataframe: pd.DataFrame,
    stage: StageConfig,
    include_audit: bool,
) -> StageExecution:
    """Execute configured data deduplication."""

    config = load_deduplication_config(_require_config(stage))

    result = deduplicate(dataframe, config)

    statistics = asdict(result.statistics)

    statistics["removal_percentage"] = result.statistics.removal_percentage

    statistics["duplicate_percentage"] = result.statistics.duplicate_percentage

    details = {
        "config_name": result.config_name,
        "matching_columns": list(result.matching_columns),
        "strategy": result.strategy,
        "has_duplicates": result.has_duplicates,
    }

    if include_audit:
        details["groups"] = [asdict(item) for item in result.groups]

        details["audit"] = [asdict(item) for item in result.audit]

    return StageExecution(
        dataframe=result.dataframe,
        statistics=statistics,
        details=details,
    )


def _run_validation(
    dataframe: pd.DataFrame,
    stage: StageConfig,
    include_audit: bool,
) -> StageExecution:
    """Execute configured data validation rules."""

    config = load_validation_config(_require_config(stage))

    result = validate(dataframe, config)

    statistics = asdict(result.statistics)

    statistics["validity_percentage"] = result.statistics.validity_percentage

    details = {
        "config_name": result.config_name,
        "is_valid": result.is_valid,
        "rule_statistics": [asdict(item) for item in result.rule_statistics],
    }

    if include_audit:
        details["violations"] = [asdict(item) for item in result.violations]

    return StageExecution(
        dataframe=dataframe,
        statistics=statistics,
        details=details,
        validation_violations=(result.statistics.total_violations),
    )


STAGE_REGISTRY = MappingProxyType(
    {
        "profiling": _run_profiling,
        "cleansing": _run_cleansing,
        "deduplication": _run_deduplication,
        "validation": _run_validation,
    }
)


def get_stage_handler(stage: str) -> StageHandler:
    """Return the handler for a supported pipeline stage."""

    if not isinstance(stage, str) or stage not in STAGE_REGISTRY:
        raise UnknownStageError(f"Unsupported pipeline stage: {stage!r}.")

    return STAGE_REGISTRY[stage]


def list_stages() -> tuple[str, ...]:
    """Return the registered pipeline stage types."""

    return tuple(STAGE_REGISTRY)
