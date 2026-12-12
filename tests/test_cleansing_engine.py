"""Core tests for the data cleansing engine."""

import pandas as pd
import pytest

from backend.cleansing.engine import cleanse
from backend.cleansing.exceptions import (
    CleansingConfigurationError,
    InvalidDatasetError,
)
from backend.cleansing.models import CleansingConfig, CleansingRule


def test_cleansing_preserves_original_dataset():
    source = pd.DataFrame(
        {"name": ["  alice  "], "customer_id": ["000123"]},
        index=[10],
    )
    original = source.copy(deep=True)

    config = CleansingConfig(
        name="customer_cleansing",
        rules=(
            CleansingRule("name", "trim_whitespace"),
            CleansingRule("name", "title_case"),
        ),
    )

    result = cleanse(source, config)

    pd.testing.assert_frame_equal(source, original)
    assert result.dataframe.loc[10, "name"] == "Alice"
    assert result.dataframe.loc[10, "customer_id"] == "000123"
    assert result.dataframe.shape == source.shape
    assert result.dataframe.index.equals(source.index)
    assert result.dataframe.columns.equals(source.columns)


def test_null_and_empty_values_are_preserved():
    source = pd.DataFrame({"name": [None, "", "  alice  "]})

    config = CleansingConfig(
        name="null_handling",
        rules=(CleansingRule("name", "trim_whitespace"),),
    )

    result = cleanse(source, config)

    assert pd.isna(source["name"].iloc[0])
    assert pd.isna(result.dataframe["name"].iloc[0])
    assert result.dataframe["name"].iloc[1] == ""
    assert result.dataframe["name"].iloc[2] == "alice"
    assert result.statistics.null_cells_skipped == 1
    assert result.statistics.empty_cells_skipped == 1
    assert result.statistics.change_events == 1


def test_audit_and_execution_statistics():
    source = pd.DataFrame({"name": ["  alice  ", "Bob"]})

    config = CleansingConfig(
        name="audit_test",
        rules=(
            CleansingRule("name", "trim_whitespace"),
            CleansingRule("name", "title_case"),
        ),
    )

    result = cleanse(source, config)
    stats = result.statistics

    assert stats.rules_executed == 2
    assert stats.cells_evaluated == 4
    assert stats.change_events == 2
    assert stats.changed_cells == 1
    assert stats.changed_records == 1
    assert stats.unchanged_records == 1

    assert len(result.changes) == 2
    assert result.changes[0].original_value == "  alice  "
    assert result.changes[0].cleansed_value == "alice"
    assert result.changes[1].original_value == "alice"
    assert result.changes[1].cleansed_value == "Alice"


def test_unknown_target_column_is_rejected():
    source = pd.DataFrame({"name": ["Alice"]})

    config = CleansingConfig(
        name="invalid_config",
        rules=(CleansingRule("missing", "uppercase"),),
    )

    with pytest.raises(CleansingConfigurationError):
        cleanse(source, config)


def test_empty_dataset_is_rejected():
    source = pd.DataFrame(columns=["name"])

    config = CleansingConfig(
        name="empty_dataset",
        rules=(CleansingRule("name", "uppercase"),),
    )

    with pytest.raises(InvalidDatasetError):
        cleanse(source, config)
