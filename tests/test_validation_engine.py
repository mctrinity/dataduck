"""Unit tests for the data validation engine."""

import pandas as pd
import pytest

from backend.validation import parse_config, validate
from backend.validation.exceptions import (
    InvalidDatasetError,
    ValidationConfigurationError,
)


def make_config(rules):
    return parse_config(
        {
            "name": "test_validation",
            "rules": rules,
        }
    )


def test_valid_dataset():
    dataframe = pd.DataFrame(
        {
            "customer_id": ["DD000001", "DD000002"],
            "email": ["alice@example.com", "bob@example.com"],
        }
    )

    config = make_config(
        [
            {"column": "customer_id", "rule": "required"},
            {"column": "customer_id", "rule": "unique"},
            {"column": "email", "rule": "email"},
        ]
    )

    result = validate(dataframe, config)
    stats = result.statistics

    assert result.is_valid is True
    assert result.config_name == "test_validation"
    assert stats.row_count == 2
    assert stats.column_count == 2
    assert stats.rules_executed == 3
    assert stats.cells_evaluated == 6
    assert stats.cells_passed == 6
    assert stats.cells_failed == 0
    assert stats.total_violations == 0
    assert stats.valid_records == 2
    assert stats.invalid_records == 0
    assert stats.validity_percentage == 100.0
    assert result.violations == ()


def test_invalid_dataset_statistics():
    dataframe = pd.DataFrame(
        {
            "customer_id": ["C001", "C002", "C002", "", "C005"],
            "email": [
                "john@example.com",
                "invalid-email",
                "jane@example.com",
                "invalid-email",
                "",
            ],
        }
    )

    config = make_config(
        [
            {"column": "customer_id", "rule": "required"},
            {"column": "customer_id", "rule": "unique"},
            {"column": "email", "rule": "email"},
        ]
    )

    result = validate(dataframe, config)
    stats = result.statistics

    assert result.is_valid is False
    assert stats.cells_evaluated == 13
    assert stats.cells_skipped == 2
    assert stats.cells_passed == 8
    assert stats.cells_failed == 5
    assert stats.total_violations == 5
    assert stats.invalid_cells == 5
    assert stats.invalid_records == 3
    assert stats.valid_records == 2
    assert stats.validity_percentage == 40.0
    assert len(result.violations) == 5


def test_multiple_violations_on_same_cell():
    dataframe = pd.DataFrame({"value": ["abc"]})

    config = make_config(
        [
            {
                "column": "value",
                "rule": "data_type",
                "parameters": {"expected_type": "integer"},
            },
            {
                "column": "value",
                "rule": "regex",
                "parameters": {"pattern": "[0-9]+"},
            },
        ]
    )

    result = validate(dataframe, config)
    stats = result.statistics

    assert stats.total_violations == 2
    assert stats.invalid_cells == 1
    assert stats.invalid_records == 1
    assert stats.valid_records == 0


def test_missing_value_handling():
    dataframe = pd.DataFrame(
        {
            "email": [
                None,
                "",
                "   ",
                pd.NA,
                "alice@example.com",
            ]
        }
    )

    config = make_config(
        [
            {"column": "email", "rule": "required"},
            {"column": "email", "rule": "email"},
        ]
    )

    result = validate(dataframe, config)
    stats = result.statistics

    assert stats.cells_evaluated == 6
    assert stats.cells_skipped == 4
    assert stats.cells_passed == 2
    assert stats.cells_failed == 4
    assert stats.invalid_records == 4
    assert stats.valid_records == 1


def test_violation_details():
    dataframe = pd.DataFrame(
        {"email": ["alice@example.com", "invalid-email"]},
        index=[100, 200],
    )

    config = make_config([{"column": "email", "rule": "email"}])

    result = validate(dataframe, config)
    violation = result.violations[0]

    assert violation.rule_index == 0
    assert violation.row_position == 1
    assert violation.column == "email"
    assert violation.rule == "email"
    assert violation.value == "invalid-email"
    assert violation.message


def test_rule_statistics():
    dataframe = pd.DataFrame({"email": ["alice@example.com", "invalid-email", ""]})

    config = make_config(
        [
            {"column": "email", "rule": "required"},
            {"column": "email", "rule": "email"},
        ]
    )

    result = validate(dataframe, config)
    required_stats, email_stats = result.rule_statistics

    assert required_stats.rule_index == 0
    assert required_stats.rule == "required"
    assert required_stats.cells_evaluated == 3
    assert required_stats.cells_skipped == 0
    assert required_stats.cells_passed == 2
    assert required_stats.cells_failed == 1

    assert email_stats.rule_index == 1
    assert email_stats.rule == "email"
    assert email_stats.cells_evaluated == 2
    assert email_stats.cells_skipped == 1
    assert email_stats.cells_passed == 1
    assert email_stats.cells_failed == 1


def test_original_dataframe_preserved():
    dataframe = pd.DataFrame(
        {
            "customer_id": ["C001", "C001"],
            "email": [" invalid-email ", None],
        },
        index=[10, 20],
    )

    original = dataframe.copy(deep=True)

    config = make_config(
        [
            {"column": "customer_id", "rule": "unique"},
            {"column": "email", "rule": "email"},
        ]
    )

    validate(dataframe, config)

    pd.testing.assert_frame_equal(dataframe, original)


@pytest.mark.parametrize(
    "dataframe",
    [
        None,
        [],
        pd.DataFrame(),
        pd.DataFrame({"value": []}),
        pd.DataFrame([["a", "b"]], columns=["value", "value"]),
        pd.DataFrame({"": ["value"]}),
        pd.DataFrame({1: ["value"]}),
        pd.DataFrame({"value": [123]}),
    ],
)
def test_reject_invalid_dataset(dataframe):
    config = make_config([])

    with pytest.raises(InvalidDatasetError):
        validate(dataframe, config)


def test_reject_missing_column():
    dataframe = pd.DataFrame({"customer_id": ["C001"]})

    config = make_config([{"column": "email", "rule": "required"}])

    with pytest.raises(ValidationConfigurationError):
        validate(dataframe, config)


def test_empty_configuration():
    dataframe = pd.DataFrame({"value": ["a", "b"]})

    result = validate(dataframe, make_config([]))
    stats = result.statistics

    assert result.is_valid is True
    assert stats.rules_configured == 0
    assert stats.rules_executed == 0
    assert stats.cells_evaluated == 0
    assert stats.total_violations == 0
    assert stats.valid_records == 2
    assert result.rule_statistics == ()
    assert result.violations == ()
