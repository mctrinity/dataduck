"""Focused tests for the DataDuck deduplication engine."""

import pandas as pd
import pytest

from backend.deduplication import (
    DeduplicationConfigurationError,
    InvalidDatasetError,
    UnknownStrategyError,
    deduplicate,
    list_strategies,
    load_config,
    parse_config,
)


@pytest.fixture
def source():
    """Provide a dataset containing exact and conflicting duplicates."""

    return pd.DataFrame(
        {
            "customer_id": ["C001", "C002", "C001", "C002", "C003"],
            "name": ["Alice", "Bob", "Alice", "Robert", "Charlie"],
        },
        index=[10, 20, 30, 40, 50],
    )


def test_default_configuration():
    config = parse_config({"name": "test"})

    assert config.matching_columns is None
    assert config.strategy == "keep_first"


def test_supported_strategies():
    assert list_strategies() == ("keep_first", "keep_last")


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"name": ""},
        {"name": "test", "matching_columns": []},
        {"name": "test", "matching_columns": "customer_id"},
        {"name": "test", "matching_columns": ["id", "id"]},
        {"name": "test", "matching_columns": [123]},
        {"name": "test", "unexpected": True},
    ],
)
def test_invalid_configuration(data):
    with pytest.raises(DeduplicationConfigurationError):
        parse_config(data)


def test_unknown_strategy():
    with pytest.raises(UnknownStrategyError):
        parse_config(
            {
                "name": "test",
                "strategy": "unsupported",
            }
        )


def test_load_configuration(tmp_path):
    path = tmp_path / "deduplication.json"
    path.write_text(
        '{"name": "test", "strategy": "keep_last"}',
        encoding="utf-8",
    )

    config = load_config(path)

    assert config.name == "test"
    assert config.strategy == "keep_last"


def test_invalid_json(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{invalid", encoding="utf-8")

    with pytest.raises(DeduplicationConfigurationError):
        load_config(path)


def test_exact_deduplication(source):
    result = deduplicate(
        source,
        parse_config({"name": "test"}),
    )

    pd.testing.assert_frame_equal(
        result.dataframe,
        source.drop_duplicates(),
    )

    assert result.has_duplicates
    assert result.statistics.removed_records == 1
    assert result.statistics.duplicate_groups == 1


@pytest.mark.parametrize(
    ("strategy", "expected_index"),
    [
        ("keep_first", [10, 20, 50]),
        ("keep_last", [30, 40, 50]),
    ],
)
def test_selected_column_matching(source, strategy, expected_index):
    result = deduplicate(
        source,
        parse_config(
            {
                "name": "test",
                "matching_columns": ["customer_id"],
                "strategy": strategy,
            }
        ),
    )

    assert result.dataframe.index.tolist() == expected_index
    assert result.statistics.removed_records == 2


def test_missing_matching_keys():
    source = pd.DataFrame(
        {
            "customer_id": [None, None, "", "", " ", " "],
            "name": ["Unknown"] * 6,
        }
    )

    result = deduplicate(
        source,
        parse_config(
            {
                "name": "test",
                "matching_columns": ["customer_id"],
            }
        ),
    )

    assert result.statistics.removed_records == 0
    pd.testing.assert_frame_equal(result.dataframe, source)


def test_exact_matching_with_missing_values():
    source = pd.DataFrame(
        {
            "customer_id": [None, None, "", "", " ", " "],
            "name": ["Unknown"] * 6,
        }
    )

    result = deduplicate(
        source,
        parse_config({"name": "test"}),
    )

    assert result.statistics.duplicate_groups == 3
    assert result.statistics.removed_records == 3
    assert result.dataframe.index.tolist() == [0, 2, 4]


def test_case_sensitive_matching():
    source = pd.DataFrame({"name": ["Alice", "ALICE", " Alice", "Alice"]})

    result = deduplicate(
        source,
        parse_config({"name": "test"}),
    )

    assert result.statistics.removed_records == 1
    assert result.dataframe["name"].tolist() == [
        "Alice",
        "ALICE",
        " Alice",
    ]


def test_no_duplicates():
    source = pd.DataFrame({"id": ["A", "B", "C"]})

    result = deduplicate(
        source,
        parse_config({"name": "test"}),
    )

    assert not result.has_duplicates
    assert result.statistics.removed_records == 0
    assert result.audit == ()
    assert result.groups == ()

    pd.testing.assert_frame_equal(result.dataframe, source)


def test_statistics_and_audit():
    source = pd.DataFrame({"id": ["A", "A", "A", "B"]})

    result = deduplicate(
        source,
        parse_config({"name": "test"}),
    )

    stats = result.statistics

    assert stats.original_records == 4
    assert stats.retained_records == 2
    assert stats.removed_records == 2
    assert stats.duplicate_groups == 1
    assert stats.duplicate_records == 3
    assert stats.unique_records == 1
    assert stats.removal_percentage == 50.0
    assert stats.duplicate_percentage == 75.0

    group = result.groups[0]

    assert group.row_positions == (0, 1, 2)
    assert group.survivor_position == 0
    assert group.removed_positions == (1, 2)

    assert len(result.audit) == 2
    assert all(entry.survivor_position == 0 for entry in result.audit)


def test_source_preservation(source):
    original = source.copy(deep=True)

    result = deduplicate(
        source,
        parse_config({"name": "test"}),
    )

    result.dataframe.iloc[0, 1] = "Modified"

    pd.testing.assert_frame_equal(source, original)


def test_duplicate_index_labels():
    source = pd.DataFrame(
        {"id": ["A", "A", "B"]},
        index=[10, 10, 10],
    )

    result = deduplicate(
        source,
        parse_config({"name": "test"}),
    )

    assert result.dataframe["id"].tolist() == ["A", "B"]
    assert result.dataframe.index.tolist() == [10, 10]
    assert result.audit[0].removed_position == 1


def test_missing_matching_column(source):
    config = parse_config(
        {
            "name": "test",
            "matching_columns": ["unknown"],
        }
    )

    with pytest.raises(DeduplicationConfigurationError):
        deduplicate(source, config)


@pytest.mark.parametrize(
    "dataset",
    [
        None,
        pd.DataFrame(),
        pd.DataFrame({"id": [123]}),
        pd.DataFrame({"": ["A"]}),
        pd.DataFrame([["A", "B"]], columns=["id", "id"]),
    ],
)
def test_invalid_dataset(dataset):
    with pytest.raises(InvalidDatasetError):
        deduplicate(
            dataset,
            parse_config({"name": "test"}),
        )


def test_deduplication_is_idempotent(source):
    config = parse_config({"name": "test"})

    first = deduplicate(source, config)
    second = deduplicate(first.dataframe, config)

    assert second.statistics.removed_records == 0

    pd.testing.assert_frame_equal(
        first.dataframe,
        second.dataframe,
    )
