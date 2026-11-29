"""Tests for dataset-level profiling."""

from dataclasses import FrozenInstanceError

import pandas as pd
import pytest

from backend.profiling.dataset import profile_dataset
from backend.profiling.exceptions import InvalidDatasetError


def test_dataset_dimensions():
    dataframe = pd.DataFrame(
        {
            "name": ["Alice", "Bob", "Charlie"],
            "city": ["London", "York", "Leeds"],
        }
    )

    result = profile_dataset(dataframe)

    assert result.row_count == 3
    assert result.column_count == 2
    assert result.total_cells == 6


def test_missing_cells():
    dataframe = pd.DataFrame({"value": ["Alice", "", " ", None, pd.NA]})

    result = profile_dataset(dataframe)

    assert result.missing_cells == 4
    assert result.populated_cells == 1
    assert result.completeness_percentage == 20.0


def test_literal_null_values_are_preserved():
    dataframe = pd.DataFrame({"value": ["NULL", "NA", "NaN", "None"]})

    result = profile_dataset(dataframe)

    assert result.missing_cells == 0
    assert result.populated_cells == 4
    assert result.completeness_percentage == 100.0


def test_exact_duplicates():
    dataframe = pd.DataFrame(
        {
            "name": ["Alice", "Alice", "Bob", "Alice"],
            "city": ["London", "London", "York", "London"],
        }
    )

    result = profile_dataset(dataframe)

    assert result.duplicate_count == 2
    assert result.unique_record_count == 2


def test_duplicates_are_case_sensitive():
    dataframe = pd.DataFrame({"value": ["Alice", "ALICE", "alice"]})

    result = profile_dataset(dataframe)

    assert result.duplicate_count == 0


def test_duplicates_are_whitespace_sensitive():
    dataframe = pd.DataFrame({"value": ["Alice", " Alice", "Alice "]})

    result = profile_dataset(dataframe)

    assert result.duplicate_count == 0


def test_all_missing_dataset():
    dataframe = pd.DataFrame({"value": ["", " ", None]})

    result = profile_dataset(dataframe)

    assert result.missing_cells == 3
    assert result.populated_cells == 0
    assert result.completeness_percentage == 0.0


def test_memory_usage():
    dataframe = pd.DataFrame({"value": ["Alice", "Bob"]})

    result = profile_dataset(dataframe)

    expected = int(dataframe.memory_usage(index=True, deep=True).sum())

    assert result.memory_usage_bytes == expected


def test_source_dataframe_unchanged():
    dataframe = pd.DataFrame({"value": ["Alice", " Bob ", "", None]})

    original = dataframe.copy(deep=True)

    profile_dataset(dataframe)

    pd.testing.assert_frame_equal(dataframe, original)


def test_profile_is_immutable():
    dataframe = pd.DataFrame({"value": ["Alice"]})
    result = profile_dataset(dataframe)

    with pytest.raises(FrozenInstanceError):
        result.row_count = 99


@pytest.mark.parametrize(
    "invalid",
    [
        None,
        [],
        {},
        "not a dataframe",
        pd.Series(["Alice"]),
    ],
)
def test_invalid_dataset_type(invalid):
    with pytest.raises(InvalidDatasetError):
        profile_dataset(invalid)


@pytest.mark.parametrize(
    "dataframe",
    [
        pd.DataFrame(),
        pd.DataFrame(columns=["name"]),
        pd.DataFrame(index=[0, 1]),
    ],
)
def test_empty_dataset(dataframe):
    with pytest.raises(InvalidDatasetError):
        profile_dataset(dataframe)


def test_duplicate_column_names():
    dataframe = pd.DataFrame(
        [["Alice", "Bob"]],
        columns=["name", "name"],
    )

    with pytest.raises(InvalidDatasetError):
        profile_dataset(dataframe)


def test_non_string_column_name():
    dataframe = pd.DataFrame({1: ["Alice"]})

    with pytest.raises(InvalidDatasetError):
        profile_dataset(dataframe)


@pytest.mark.parametrize(
    "value",
    [123, 1.5, True],
)
def test_non_string_cell_values(value):
    dataframe = pd.DataFrame(
        {"value": ["Alice", value]},
        dtype=object,
    )

    with pytest.raises(InvalidDatasetError):
        profile_dataset(dataframe)


def test_all_null_string_dtype_dataset():
    dataframe = pd.DataFrame(
        {
            "value": pd.Series(
                [pd.NA, pd.NA],
                dtype="string",
            )
        }
    )

    result = profile_dataset(dataframe)

    assert result.missing_cells == 2
    assert result.populated_cells == 0
    assert result.completeness_percentage == 0.0


@pytest.mark.parametrize("name", ["", " ", "\t"])
def test_blank_column_name(name):
    dataframe = pd.DataFrame(
        [["Alice"]],
        columns=[name],
    )

    with pytest.raises(InvalidDatasetError):
        profile_dataset(dataframe)


def test_tuple_column_name():
    dataframe = pd.DataFrame(
        [["Alice"]],
        columns=[("group", "name")],
    )

    with pytest.raises(InvalidDatasetError):
        profile_dataset(dataframe)


def test_multiindex_column_names():
    dataframe = pd.DataFrame(
        [["Alice", "Bob"]],
        columns=pd.MultiIndex.from_tuples([("group", "first"), ("group", "second")]),
    )

    with pytest.raises(InvalidDatasetError):
        profile_dataset(dataframe)


@pytest.mark.parametrize("name", ["Pr\u00e9nom", " name "])
def test_valid_column_names_preserved(name):
    dataframe = pd.DataFrame(
        [["Alice"]],
        columns=[name],
    )

    result = profile_dataset(dataframe)

    assert result.column_count == 1
    assert dataframe.columns.tolist() == [name]
