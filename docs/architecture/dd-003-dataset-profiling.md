# DD-003 - Dataset Profiling Engine

## 1. Overview

The DataDuck Dataset Profiling Engine analyzes string-based
datasets without modifying their original values.

It provides dataset-level statistics, column-level statistics,
conservative data type inference, character pattern recognition,
capitalization analysis, and value frequency distributions.

The engine is dataset-agnostic and integrates with the lossless
CSV ingestion engine implemented in DD-002.

## 2. Objectives

- Understand dataset structure before cleansing.
- Identify missing and incomplete values.
- Identify exact duplicate records.
- Analyze value frequencies and cardinality.
- Infer probable column data types.
- Identify character patterns and capitalization distributions.
- Preserve original source data.
- Produce structured, JSON-serializable profiling results.
- Provide a foundation for future cleansing and validation rules.

## 3. Component Architecture

Processing workflow:

    CSV source file
        |
        v
    DD-002 CSV Ingestion
        |
        v
    Pandas DataFrame
        |
        v
    DD-003 Dataset Profiling
        |
        +-- Dataset statistics
        +-- Column statistics
        +-- Data type inference
        +-- Character pattern analysis
        +-- Capitalization analysis
        |
        v
    Structured ProfileResult
        |
        v
    Future API, UI, and quality reporting

## 4. Module Structure

    backend/profiling/
        __init__.py
        exceptions.py
        models.py
        utils.py
        dataset.py
        column.py
        inference.py
        patterns.py
        profiler.py

### Module Responsibilities

| Module | Responsibility |
|---|---|
| exceptions.py | Profiling-specific exceptions |
| models.py | Immutable profiling result models |
| utils.py | Missing-value detection and percentage calculations |
| dataset.py | Dataset-level statistics and input validation |
| column.py | Column-level statistics |
| inference.py | Conservative data type inference |
| patterns.py | Character patterns and capitalization |
| profiler.py | Unified profiling entry point |

## 5. Dataset-Level Statistics

The engine calculates:

- Row count
- Column count
- Total cell count
- Missing cell count
- Populated cell count
- Completeness percentage
- Exact duplicate count
- Unique record count
- Deep DataFrame memory usage in bytes

Duplicate counts represent repeated records beyond the first
occurrence.

Duplicate detection is case-sensitive and whitespace-sensitive.

### Input Validation Policy

The profiling engine requires string-based DataFrames with
at least one row and one column.

Column names must be:

- Strings
- Non-empty
- Not whitespace-only
- Unique within the dataset

Numeric, tuple, and MultiIndex column labels are rejected.

Valid Unicode names and names containing surrounding
whitespace are preserved without modification.

Non-null cell values must be strings.

Invalid inputs raise InvalidDatasetError.

## 6. Column-Level Statistics

Each column profile contains:

- Column name
- Inferred data type
- Total value count
- Missing value count
- Populated value count
- Completeness percentage
- Distinct value count
- Unique value count
- Minimum value length
- Maximum value length
- Average value length
- Leading and trailing whitespace count
- Most frequent values
- Most frequent character patterns
- Capitalization distribution

Distinct count represents the number of different populated
values.

Unique count represents populated values occurring exactly once.

Length statistics exclude missing values but preserve the
original whitespace of populated values.

## 7. Missing-Value Policy

The following are considered missing:

- Actual null values
- Empty strings
- Whitespace-only strings

The following literal strings are preserved as populated values:

- NULL
- NA
- NaN
- None

Completeness is calculated as:

    populated count / total count * 100

Percentages are rounded to two decimal places.

Completeness does not represent overall data quality.
Optional fields may legitimately contain missing values.

## 8. Data Type Inference

Supported inferred types:

| Type | Example |
|---|---|
| empty | Empty or entirely missing column |
| text | London |
| integer | 123 |
| decimal | 12.50 |
| date | 2026-11-30 |
| boolean | true |
| mixed | Numeric and textual values |

Inference is conservative and does not convert source values.

Leading-zero identifiers, telephone numbers, postcodes,
scientific notation, timestamps, currency values, and localized
numeric formats may remain classified as text.

Date inference supports valid ISO calendar dates.

Boolean inference supports case-insensitive true and false.

A mixture of integers and decimals is classified as decimal.

## 9. Character Pattern Analysis

Character patterns describe the structure of populated values.

| Symbol | Meaning |
|---|---|
| A | Uppercase letter |
| a | Lowercase letter |
| 9 | Decimal digit |
| L | Other alphabetic character |
| Space | Whitespace character |

Other characters are retained in the pattern.

Examples:

| Original value | Character pattern |
|---|---|
| SW1A 1AA | AA9A 9AA |
| INVALID | AAAAAAA |
| DD000001 | AA999999 |
| 07700 900001 | 99999 999999 |
| 2026-11-30 | 9999-99-99 |
| Michael | Aaaaaaa |
| abc@example.com | aaa@aaaaaaa.aaa |

Character patterns are descriptive indicators, not validation
rules.

## 10. Capitalization Analysis

Supported categories:

- uppercase
- lowercase
- title_case
- mixed_case
- uncased

Capitalization distributions exclude missing values.

Classification follows Python string classification rules.
A mixed-case value is not necessarily incorrect.

## 11. Frequency Analysis

Frequency reports are ordered by:

1. Descending occurrence count.
2. Ascending lexical value for equal occurrence counts.

Frequency percentages use populated values as the denominator.

The default top_n value is 10.

Setting top_n to zero disables top-value and top-pattern
outputs without disabling capitalization distributions.

Negative integers, Boolean values, fractional values, strings,
and null configuration values are rejected.

## 12. Public Entry Point

    from backend.ingestion.reader import read_csv
    from backend.profiling.profiler import profile

    ingestion = read_csv("datasets/raw/customers_dirty.csv")

    result = profile(
        ingestion.dataframe,
        top_n=10,
    )

The result can be serialized to JSON:

    import json
    from dataclasses import asdict

    report = json.dumps(
        asdict(result),
        indent=2,
        allow_nan=False,
    )

## 13. Functional Validation

The profiling engine was validated using synthetic customer
datasets generated by DD-001 and ingested by DD-002.

| Metric | Clean dataset | Dirty dataset |
|---|---:|---:|
| Records | 1000 | 1050 |
| Columns | 17 | 17 |
| Total cells | 17000 | 17850 |
| Missing cells | 2113 | 2325 |
| Populated cells | 14887 | 15525 |
| Completeness | 87.57% | 86.97% |
| Exact duplicates | 0 | 50 |
| Unique records | 1000 | 1000 |
| Memory usage bytes | 1001214 | 1050185 |

The dirty dataset produced a complete profiling report of
20968 bytes using top_n=10 and default JSON serialization.

All 17 columns passed pattern and capitalization consistency
checks.

Source DataFrame preservation and JSON serialization were
successfully verified.

## 14. Defect Remediation

### DD-003-BUG-001

Component:

    Dataset and column input validation

Issue:

An empty Pandas StringDtype Series caused an unsupported
all() reduction after applying Series.map().

Exception:

    TypeError: Cannot perform reduction 'all' with string dtype

Corrective action:

Replace the Pandas map-and-reduce implementation with Python
built-in all() and a generator expression.

Affected modules:

- dataset.py
- column.py

Regression coverage:

- Empty string-typed Series
- All-null string-typed dataset
- All-null string-typed column

Status: Resolved and verified.

### DD-003-BUG-002

Component:

    Dataset and column name validation

Issue:

Empty and whitespace-only column names were accepted by the
profiling engine, inconsistent with DD-002 header validation.

Corrective action:

- Reject empty and whitespace-only column names.
- Validate column names before accessing DataFrame columns.
- Preserve valid Unicode column names.
- Preserve whitespace in otherwise valid column names.

Affected modules:

- dataset.py
- column.py

Regression coverage:

- Empty column names
- Whitespace-only column names
- Tab-only column names
- Tuple column labels
- MultiIndex column labels
- Unicode column names
- Valid column names containing surrounding whitespace

Validation results:

- Additional regression cases: 13
- Targeted regression: 76 passed in 0.46 seconds
- Full regression: 426 passed in 4.60 seconds

Status: Resolved and verified.

## 15. Automated Testing

| Test module | Tests |
|---|---:|
| test_profiling_dataset.py | 31 |
| test_profiling_column.py | 45 |
| test_profiling_inference.py | 57 |
| test_profiling_patterns.py | 62 |
| test_profiling_integration.py | 30 |
| Total DD-003 tests | 225 |

Full project regression:

| Component | Tests |
|---|---:|
| DD-001 Synthetic Data Generator | 128 |
| DD-002 CSV Ingestion | 73 |
| DD-003 Dataset Profiling | 225 |
| Total | 426 |

Final regression results:

- Tests collected: 426
- Tests passed: 426
- Tests failed: 0
- Execution duration: 4.60 seconds
- Test success rate: 100%

Validation environment:

- Windows
- Python 3.12.9
- Pandas 3.1.1
- pytest 9.2.0

## 16. Code Quality

- Ruff lint: PASS
- Ruff formatting: PASS
- Files already formatted: 34
- Dependency integrity: PASS
- Additional dependencies: None

Validation commands:

    python -m ruff check .
    python -m ruff format --check .
    python -m pip check
    python -m pytest -q --tb=short

## 17. Data Integrity

The profiling engine does not perform cleansing,
normalization, deduplication, or value replacement.

Integration tests verify:

- Source DataFrame preservation
- Source CSV byte preservation
- Source file modification timestamp preservation
- SHA-256 fingerprint consistency
- Column order preservation
- Leading-zero identifier preservation
- Deterministic profiling results
- JSON serialization
- Immutable result models

## 18. Known Limitations

- Processing is performed in memory.
- Large-file performance has not been benchmarked.
- Linux compatibility has not yet been validated.
- Code coverage percentage has not been measured.
- Frequency calculations may be expensive for high-cardinality
  columns.
- Standalone helper functions assume string-based input.
- Non-string, blank, and MultiIndex column labels are unsupported.
- Unicode classification is not language-specific.
- Type inference does not establish semantic correctness.
- Character patterns do not establish field validity.
- Frequency reports may expose sensitive source values.
- Report redaction and access controls are deferred.
- Asynchronous and distributed processing are deferred.
- API and user interface integration are deferred.

## 19. Acceptance Criteria

| Acceptance criterion | Status |
|---|---|
| Dataset-level profiling | PASS |
| Column-level profiling | PASS |
| Missing-value analysis | PASS |
| Exact duplicate detection | PASS |
| Conservative type inference | PASS |
| Character pattern analysis | PASS |
| Capitalization analysis | PASS |
| Configurable frequency reports | PASS |
| Source data preservation | PASS |
| JSON serialization | PASS |
| DD-002 integration | PASS |
| Automated regression testing | PASS |
| Code quality checks | PASS |
| Documentation and final review | PASS |
| Pull request and merge | Pending |

## 20. Next Development Activity

DD-004 - Data Cleansing Engine

The profiling results will provide a foundation for configurable
cleansing operations, including whitespace removal,
capitalization normalization, and other rule-driven
transformations.

Cleansing must preserve the original dataset and provide
traceable transformation results.
