# DD-005 — Data Validation Engine

## 1. Overview

The DataDuck Data Validation Engine provides configurable,
rule-based assessment of dataset quality without modifying
the original dataset.

It evaluates individual cells and records against predefined
validation rules and produces detailed violations, per-rule
statistics, and dataset-level validity metrics.

DD-005 is part of the DataDuck v0.1.0 core engine foundation.

## 2. Objectives

- Provide reusable and configurable validation rules.
- Detect missing, malformed, duplicate, and non-compliant values.
- Support JSON-based validation configurations.
- Produce detailed and traceable validation violations.
- Calculate cell-level and record-level validation statistics.
- Preserve original dataset contents and structure.
- Integrate with existing ingestion and cleansing engines.
- Maintain compatibility with existing DataDuck components.

## 3. Architecture

### 3.1 Module Structure

    backend/validation/
        __init__.py
        config.py
        engine.py
        exceptions.py
        models.py
        registry.py
        validators.py

    configs/rules/
        customer_validation.json

    tests/
        test_validation_config.py
        test_validation_engine.py
        test_validation_registry.py
        test_validation_validators.py

### 3.2 Component Responsibilities

| Component | Responsibility |
|---|---|
| models.py | Validation configuration, violations, statistics, and results |
| exceptions.py | Validation-specific exception hierarchy |
| validators.py | Individual validation rule implementations |
| config.py | Configuration parsing and parameter validation |
| registry.py | Rule registration, lookup, and preparation |
| engine.py | Dataset validation and result aggregation |
| __init__.py | Public validation interfaces |

### 3.3 Logical Data Flow

    Source Dataset
          |
          v
    DD-002 CSV Ingestion
          |
          v
    pandas DataFrame
          |
          v
    DD-005 Validation Engine
          |
          +-- Configuration Validation
          +-- Rule Registry
          +-- Rule Execution
          +-- Violation Collection
          +-- Statistics Aggregation
          |
          v
    ValidationResult

Validation may also be executed against datasets produced
by DD-004 Data Cleansing.

## 4. Supported Validation Rules

| Rule | Description | Parameters |
|---|---|---|
| required | Rejects missing or whitespace-only values | None |
| data_type | Validates textual data type representation | expected_type |
| email | Validates basic email address structure | None |
| regex | Validates the entire value against a pattern | pattern |
| numeric_range | Validates inclusive numeric boundaries | minimum, maximum |
| date_format | Validates a strict date or timestamp format | format |
| allowed_values | Validates membership in an allowed list | values, case_sensitive |
| unique | Detects repeated non-missing values | None |
| length | Validates inclusive string length boundaries | minimum, maximum |

Supported data types:

- string
- integer
- decimal
- boolean

Numeric validation uses Decimal-based comparisons.

Boolean validation accepts true and false without regard
to letter case.

Allowed-value validation is case-sensitive by default.

Email validation checks basic address structure and does
not verify mailbox existence or deliverability.

## 5. Configuration

Validation rules are defined using JSON configuration files.

Example:

    {
      "name": "example_validation",
      "rules": [
        {
          "column": "customer_id",
          "rule": "required"
        },
        {
          "column": "customer_id",
          "rule": "unique"
        },
        {
          "column": "email",
          "rule": "email"
        },
        {
          "column": "age",
          "rule": "numeric_range",
          "parameters": {
            "minimum": 18,
            "maximum": 100
          }
        }
      ]
    }

Configuration validation rejects:

- Invalid configuration structures.
- Unsupported validation rules.
- Missing or unexpected parameters.
- Invalid parameter types.
- Invalid regular expressions.
- Invalid numeric or length boundaries.
- Invalid date formats.
- References to unavailable dataset columns.

Configurations are loaded using UTF-8 with optional BOM support.

## 6. Validation Execution

The validation engine:

1. Validates the input DataFrame.
2. Validates the configuration and target columns.
3. Prepares each configured validator.
4. Executes rules in configuration order.
5. Evaluates or skips individual values.
6. Records validation violations.
7. Aggregates per-rule and dataset-level statistics.
8. Returns a ValidationResult.

### 6.1 Missing Values

Missing values include:

- Null values.
- Empty strings.
- Whitespace-only strings.

The required rule evaluates missing values and reports
violations.

Other validation rules skip missing values.

This avoids reporting format violations for values that
are absent rather than malformed.

### 6.2 Uniqueness

Uniqueness is evaluated using occurrence counts across
the target column.

All occurrences of a duplicated non-missing value are
reported as violations, including the first occurrence.

Uniqueness validation does not remove duplicate records.

### 6.3 Dataset Requirements

The engine requires a non-empty pandas DataFrame with:

- Unique column names.
- Non-blank string column names.
- String or missing cell values.

The engine does not automatically convert populated
non-string values into strings.

### 6.4 Dataset Preservation

Validation is read-only.

The engine preserves:

- Original cell values.
- Row count.
- Column count.
- Column order.
- DataFrame index.
- Original source files.

## 7. Validation Results

### 7.1 ValidationViolation

Each violation contains:

- Rule index.
- Row position.
- Column name.
- Validation rule.
- Original value, with null values normalized to None.
- Validation message.

Rule indices and row positions are zero-based.

Row positions are independent of DataFrame index labels.

### 7.2 RuleStatistics

Per-rule statistics include:

- Rule index.
- Column name.
- Validation rule.
- Cells evaluated.
- Cells skipped.
- Cells passed.
- Cells failed.

### 7.3 ValidationStatistics

Dataset-level statistics include:

- Row count.
- Column count.
- Rules configured.
- Rules executed.
- Cells evaluated.
- Cells skipped.
- Cells passed.
- Cells failed.
- Total violations.
- Distinct invalid cells.
- Distinct invalid records.
- Valid records.
- Validity percentage.

Validity percentage is calculated as:

    Validity = (Valid Records / Total Records) * 100

Multiple violations may occur within the same cell
or record.

Evaluated and skipped cell counts represent rule-cell
evaluation opportunities, not distinct dataset cells.

### 7.4 ValidationResult

The result contains:

- Configuration name.
- Dataset-level statistics.
- Per-rule statistics.
- Validation violations.
- Dataset validity indicator.

A dataset is considered valid when no configured
validation rule produces a violation.

## 8. Error Handling

| Exception | Purpose |
|---|---|
| ValidationError | Base validation exception |
| ValidationConfigurationError | Invalid validation configuration |
| UnknownRuleError | Unsupported validation rule |
| InvalidDatasetError | Invalid input dataset |
| ValidationExecutionError | Unexpected validation execution failure |

## 9. Customer Validation Configuration

Configuration file:

    configs/rules/customer_validation.json

Configuration name:

    customer_data_validation

The configuration contains 21 validation rules across
13 customer dataset columns.

| Rule | Configured Count |
|---|---:|
| required | 11 |
| regex | 3 |
| allowed_values | 3 |
| date_format | 2 |
| unique | 1 |
| email | 1 |
| Total | 21 |

The configuration is designed for DataDuck's synthetic
United Kingdom customer dataset.

Customer identifier, postcode, telephone, and allowed-value
rules reflect the synthetic dataset specification.

They are not intended as universal customer validation rules.

## 10. Baseline Validation Results

Validation performed on December 13, 2026.

| Metric | Clean Dataset | Dirty Dataset |
|---|---:|---:|
| Records | 1,000 | 1,050 |
| Columns | 17 | 17 |
| Rules executed | 21 | 21 |
| Cells evaluated | 21,000 | 21,987 |
| Cells skipped | 0 | 63 |
| Cells passed | 21,000 | 21,673 |
| Cells failed | 0 | 314 |
| Total violations | 0 | 314 |
| Invalid cells | 0 | 314 |
| Invalid records | 0 | 272 |
| Valid records | 1,000 | 778 |
| Validity | 100.00% | 74.10% |

### 10.1 Dirty Dataset Violations

| Rule | Violations |
|---|---:|
| required | 107 |
| unique | 100 |
| email | 55 |
| regex | 52 |
| Total | 314 |

The aggregate violation counts are consistent with the
synthetic defect generation process.

Individual violations have not been independently reconciled
against the generator audit trail.

## 11. Cleansing Integration

DD-004 and DD-005 were exercised together using the
dirty customer dataset.

| Metric | Before Cleansing | After Cleansing |
|---|---:|---:|
| Records | 1,050 | 1,050 |
| Columns | 17 | 17 |
| Total violations | 314 | 314 |
| Invalid records | 272 | 272 |
| Valid records | 778 | 778 |
| Validity | 74.10% | 74.10% |
| Cleansing change events | N/A | 97 |

The unchanged validity score is expected.

The current cleansing configuration addresses formatting
and standardization, while the validation configuration
primarily measures required fields, uniqueness, and
structural compliance.

Cleansing and validation represent separate data quality
capabilities.

Original DataFrame, dataset structure, and source CSV
checksum preservation checks passed.

## 12. Testing

### 12.1 Unit Tests

| Test Module | Passed |
|---|---:|
| Validation validators | 51 |
| Validation configuration | 31 |
| Validation registry | 18 |
| Validation engine | 17 |
| Total | 117 |

### 12.2 Regression Testing

| Metric | Result |
|---|---|
| Existing regression tests | 680 passed |
| New validation tests | 117 passed |
| Total regression tests | 797 passed |
| Failures | 0 |
| Runtime | 5.57 seconds |
| Ruff formatting | PASS |
| Repository-wide Ruff lint | PASS |

Test environment:

- Windows
- Python 3.12.9
- pytest 9.2.0

## 13. Design Decisions and Limitations

- Validation is read-only and does not repair violations.
- Validation rules are configuration-driven.
- Missing values are skipped by non-required rules.
- Duplicate detection flags all repeated occurrences.
- Validation statistics distinguish violations from
  distinct invalid cells and records.
- An empty rule configuration produces no violations.
  This does not establish that a dataset is defect-free.
- Validity measures compliance with configured rules,
  not comprehensive data quality.
- Email validation does not verify deliverability.
- Postcode validation checks structure rather than existence.
- The customer phone rule is specific to synthetic data.
- Inappropriate-word detection is not included in DD-005.
- Cross-column business rules are not yet supported.
- Large-scale performance has not yet been benchmarked.
- Validation results are held in memory.
- No additional third-party dependencies were introduced.

## 14. Future Enhancements

Potential future enhancements include:

- Cross-column validation rules.
- Custom business rule support.
- Rule severity and quality thresholds.
- Validation report export.
- Historical validation metrics.
- Database-backed validation results.
- API integration.
- Distributed validation execution.
- User interface for rule configuration and results.

## 15. Implementation Status

DD-005 core implementation is complete.

Local unit testing, integration testing, regression testing,
and code quality checks have passed.

Git commit, pull request, and merge remain pending.
