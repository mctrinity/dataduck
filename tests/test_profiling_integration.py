"""End-to-end tests for ingestion and dataset profiling."""

import hashlib
import json
from dataclasses import FrozenInstanceError, asdict

import pandas as pd
import pytest

from backend.ingestion.reader import read_csv
from backend.profiling.exceptions import (
    InvalidDatasetError,
    ProfilingConfigurationError,
)
from backend.profiling.profiler import profile


@pytest.fixture
def sample_csv(tmp_path):
    path = tmp_path / "sample.csv"

    content = (
        "id,name,email,postcode\n"
        "001,Alice,alice@example.com,SW1A 1AA\n"
        "002,BOB,bob.example.com,INVALID\n"
        "003,,charlie@example.com,SW1A 1AA\n"
        "001,Alice,alice@example.com,SW1A 1AA\n"
        "004, David ,, \n"
    )

    path.write_bytes(content.encode("utf-8"))

    return path


@pytest.fixture
def ingested(sample_csv):
    return read_csv(sample_csv)


@pytest.fixture
def profiled(ingested):
    return profile(ingested.dataframe)


def test_ingestion_to_profiling(ingested, profiled):
    assert profiled.dataset.row_count == 5
    assert profiled.dataset.column_count == 4

    assert profiled.dataset.row_count == ingested.metadata.row_count
    assert profiled.dataset.column_count == ingested.metadata.column_count


def test_dataset_statistics(profiled):
    result = profiled.dataset

    assert result.total_cells == 20
    assert result.missing_cells == 3
    assert result.populated_cells == 17
    assert result.completeness_percentage == 85.0
    assert result.duplicate_count == 1
    assert result.unique_record_count == 4


def test_column_order_preserved(ingested, profiled):
    assert (
        tuple(column.name for column in profiled.columns) == ingested.metadata.columns
    )


def test_column_count_consistency(profiled):
    assert len(profiled.columns) == profiled.dataset.column_count


def test_missing_count_consistency(profiled):
    assert (
        sum(column.missing_count for column in profiled.columns)
        == profiled.dataset.missing_cells
    )


def test_populated_count_consistency(profiled):
    assert (
        sum(column.populated_count for column in profiled.columns)
        == profiled.dataset.populated_cells
    )


def test_leading_zero_identifiers(ingested, profiled):
    assert ingested.dataframe["id"].tolist() == [
        "001",
        "002",
        "003",
        "001",
        "004",
    ]

    assert profiled.columns[0].inferred_type == "text"


def test_name_statistics(profiled):
    column = profiled.columns[1]

    assert column.name == "name"
    assert column.missing_count == 1
    assert column.populated_count == 4
    assert column.whitespace_count == 1
    assert column.distinct_count == 3
    assert column.unique_count == 2


def test_email_pattern_detection(profiled):
    column = profiled.columns[2]

    patterns = {item.value: item.count for item in column.top_patterns}

    assert patterns["aaa.aaaaaaa.aaa"] == 1
    assert patterns["aaaaa@aaaaaaa.aaa"] == 2


def test_postcode_pattern_detection(profiled):
    column = profiled.columns[3]

    patterns = {item.value: item.count for item in column.top_patterns}

    assert patterns["AA9A 9AA"] == 3
    assert patterns["AAAAAAA"] == 1


def test_capitalization_consistency(profiled):
    for column in profiled.columns:
        assert (
            sum(item.count for item in column.capitalization_distribution)
            == column.populated_count
        )


def test_pattern_count_consistency(profiled):
    for column in profiled.columns:
        assert sum(item.count for item in column.top_patterns) <= column.populated_count


def test_source_dataframe_unchanged(ingested):
    original = ingested.dataframe.copy(deep=True)

    profile(ingested.dataframe)

    pd.testing.assert_frame_equal(
        ingested.dataframe,
        original,
    )


def test_source_file_unchanged(sample_csv):
    original = sample_csv.read_bytes()
    original_mtime = sample_csv.stat().st_mtime_ns

    ingested = read_csv(sample_csv)

    profile(ingested.dataframe)

    assert sample_csv.read_bytes() == original
    assert sample_csv.stat().st_mtime_ns == original_mtime

    assert ingested.metadata.sha256 == hashlib.sha256(original).hexdigest()


def test_json_serialization(profiled):
    serialized = json.dumps(
        asdict(profiled),
        allow_nan=False,
    )

    restored = json.loads(serialized)

    assert restored["dataset"]["row_count"] == 5
    assert len(restored["columns"]) == 4


def test_deterministic_results(ingested):
    first = profile(ingested.dataframe)
    second = profile(ingested.dataframe)

    assert first == second


def test_result_immutable(profiled):
    with pytest.raises(FrozenInstanceError):
        profiled.columns = ()


@pytest.mark.parametrize("top_n", [0, 1, 2, 10])
def test_frequency_limits(ingested, top_n):
    result = profile(
        ingested.dataframe,
        top_n=top_n,
    )

    for column in result.columns:
        assert len(column.top_values) <= top_n
        assert len(column.top_patterns) <= top_n

        assert (
            sum(item.count for item in column.capitalization_distribution)
            == column.populated_count
        )


@pytest.mark.parametrize(
    "top_n",
    [-1, True, 1.5, "10", None],
)
def test_invalid_configuration(ingested, top_n):
    with pytest.raises(ProfilingConfigurationError):
        profile(ingested.dataframe, top_n=top_n)


@pytest.mark.parametrize(
    "dataframe",
    [
        None,
        pd.DataFrame(),
        pd.DataFrame(columns=["value"]),
        pd.DataFrame({"value": [123]}),
    ],
)
def test_invalid_dataset(dataframe):
    with pytest.raises(InvalidDatasetError):
        profile(dataframe)
