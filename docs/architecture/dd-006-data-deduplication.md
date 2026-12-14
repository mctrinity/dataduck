# DD-006 — Data Deduplication Engine

## 1. Overview

| Attribute | Value |
|---|---|
| Feature ID | DD-006 |
| Component | Data Deduplication Engine |
| Implementation date | 2026-12-14 |
| Feature branch | feature/dd-006-data-deduplication |
| Language | Python 3.12 |
| Data processing library | pandas |
| Status | Implemented and locally verified |

The DataDuck Data Deduplication Engine provides configurable,
deterministic duplicate detection and removal while preserving
the original dataset and maintaining an auditable record of
removed records.

## 2. Objectives

- Detect exact duplicate records.
- Support configurable matching columns.
- Support deterministic survivor selection.
- Preserve original dataset integrity.
- Produce duplicate groups and removal audit records.
- Provide deduplication statistics.
- Integrate with the existing CSV ingestion engine.
- Avoid introducing additional dependencies.

## 3. Scope

### Included

- Full-record exact matching.
- Selected-column exact matching.
- Composite matching keys.
- Keep-first and keep-last survivor selection.
- Missing matching-key protection.
- Duplicate grouping and removal audit.
- Deduplication statistics.
- Non-destructive DataFrame processing.
- Processed CSV export through the integration workflow.

### Excluded

- Fuzzy matching and similarity scoring.
- Probabilistic record linkage.
- Automatic record merging and conflict resolution.
- Cross-dataset and distributed deduplication.
- Persistent audit storage.
- API and user interface integration.

## 4. Component Architecture

```text
backend/deduplication/
    __init__.py
    config.py
    engine.py
    exceptions.py
    models.py
    registry.py
    strategies.py

configs/rules/
    customer_deduplication.json

tests/deduplication/
    test_deduplication.py
```

| Component | Responsibility |
|---|---|
| __init__.py | Public module interfaces |
| config.py | Configuration loading and validation |
| engine.py | Duplicate detection and removal |
| exceptions.py | Deduplication-specific exceptions |
| models.py | Configuration, statistics, groups and audit models |
| registry.py | Survivor strategy registration |
| strategies.py | Deterministic survivor selection |

## 5. Processing Workflow

```mermaid
flowchart TD
    A[Input DataFrame] --> B[Validate Dataset]
    B --> C[Validate Configuration]
    C --> D[Resolve Matching Columns]
    D --> E[Resolve Survivor Strategy]
    E --> F[Build Matching Groups]
    F --> G[Identify Duplicate Groups]
    G --> H[Select Survivors]
    H --> I[Generate Removal Audit]
    I --> J[Build Independent Output DataFrame]
    J --> K[Calculate Statistics]
    K --> L[Return Deduplication Result]
```

The engine does not modify the input DataFrame.
CSV export is performed separately by the calling workflow.

## 6. Configuration

Default customer deduplication configuration:

```json
{
    "name": "customer_data_deduplication",
    "matching_columns": null,
    "strategy": "keep_first"
}
```

| Field | Description |
|---|---|
| name | Configuration identifier |
| matching_columns | Null for all columns, or a list of selected columns |
| strategy | Survivor selection strategy |

### Selected-column matching

```json
{
    "name": "customer_id_deduplication",
    "matching_columns": ["customer_id"],
    "strategy": "keep_first"
}
```

### Composite matching keys

```json
{
    "name": "customer_composite_deduplication",
    "matching_columns": ["first_name", "last_name", "date_of_birth"],
    "strategy": "keep_first"
}
```

All configured matching columns must match for records
to belong to the same duplicate group.

Composite keys should be selected carefully because matching
personal attributes do not necessarily establish identity.

Selected-column matching may discard conflicting non-key
values without merging or reconciling them.

## 7. Matching Behaviour

### Full-record matching

When matching_columns is null, all dataset columns are used
to construct the matching key.

Only records with equivalent values across all columns
are grouped together.

### Selected-column matching

When matching_columns contains an explicit list, only
the specified columns participate in matching.

Records containing missing values in any selected matching
column are excluded from duplicate grouping.

### Value comparison

- Matching is case-sensitive.
- Leading and trailing whitespace is preserved.
- Empty strings and whitespace-only strings remain distinct
  during full-record matching.
- Scalar missing values are normalized to None for matching.
- Selected-column matching treats null, empty and whitespace-only
  matching values as missing.
- No implicit cleansing or type conversion is performed.

## 8. Survivor Selection Strategies

| Strategy | Behaviour |
|---|---|
| keep_first | Retain the earliest row position |
| keep_last | Retain the latest row position |

Survivor selection uses positional row numbers rather than
DataFrame index labels.

Retained records preserve their relative source order
and original DataFrame index labels.

The strategy registry uses a read-only mapping.

## 9. Public Interfaces

```python
from backend.deduplication import (
    deduplicate,
    load_config,
    parse_config,
    list_strategies,
)
```

### Usage

```python
from backend.ingestion.reader import read_csv
from backend.deduplication import deduplicate, load_config

source = read_csv(
    "datasets/raw/customers_dirty.csv"
).dataframe

config = load_config(
    "configs/rules/customer_deduplication.json"
)

result = deduplicate(source, config)

print(result.statistics)
print(result.groups)
print(result.audit)

result.dataframe.to_csv(
    "datasets/processed/customers_deduplicated.csv",
    index=False,
    encoding="utf-8",
)
```

## 10. Data Models

| Model | Responsibility |
|---|---|
| DeduplicationConfig | Matching columns and survivor strategy |
| DuplicateGroup | Matching values, group members and survivor |
| DeduplicationAudit | Removed row and survivor traceability |
| DeduplicationStatistics | Record counts and percentages |
| DeduplicationResult | Output DataFrame, metadata, statistics and audit |

The engine uses frozen dataclasses.

The result DataFrame remains independently mutable.
Frozen dataclasses do not make the DataFrame itself immutable.

## 11. Statistics Definitions

| Metric | Definition |
|---|---|
| original_records | Number of input records |
| retained_records | Number of output records |
| removed_records | Number of discarded duplicate records |
| column_count | Number of dataset columns |
| duplicate_groups | Number of groups containing multiple records |
| duplicate_records | All records participating in duplicate groups |
| unique_records | Records outside detected duplicate groups |
| removal_percentage | Removed records divided by original records times 100 |
| duplicate_percentage | Duplicate records divided by original records times 100 |

Statistics reconciliation:

```text
original_records = retained_records + removed_records

removed_records = duplicate_records - duplicate_groups

retained_records = unique_records + duplicate_groups
```

Records excluded from selected-column matching because of
missing keys are counted outside detected duplicate groups.

Consequently, unique_records does not necessarily establish
business-level uniqueness.

## 12. Audit and Traceability

Each removed record produces one audit entry containing:

- Duplicate group identifier.
- Original removed row position.
- Original survivor row position.
- Matching key values.
- Applied survivor selection strategy.

Group identifiers and row positions are zero-based.

The audit is returned in memory as part of the result.

The audit does not contain a complete copy of every removed
record and is not a standalone reconstruction mechanism.

The original dataset should be retained for recovery
and investigation.

Matching values may contain personal information and should
be protected according to applicable data handling requirements.

## 13. Dataset Safety

The engine validates:

- Input is a pandas DataFrame.
- Input dataset is not empty.
- Column names are non-blank strings.
- Column names are unique.
- Values are strings or supported scalar missing values.
- Configured matching columns exist.
- Survivor strategy is supported.

The output is created as an independent DataFrame.

The input DataFrame is not modified.

Retained records preserve their values, column order
and original DataFrame index labels.

CSV export excludes DataFrame index labels.

## 14. Exception Handling

| Exception | Purpose |
|---|---|
| DeduplicationError | Base exception |
| DeduplicationConfigurationError | Invalid configuration |
| UnknownStrategyError | Unsupported survivor strategy |
| InvalidDatasetError | Invalid input dataset |
| DeduplicationExecutionError | Survivor selection execution failure |

Invalid input and configuration are rejected before
duplicate removal.

## 15. Integration Verification

The engine was verified against DataDuck synthetic
customer datasets generated using the existing generator.

Configuration:

- Matching mode: full-record exact matching.
- Matching columns: 17.
- Strategy: keep_first.

| Metric | Clean dataset | Dirty dataset |
|---|---:|---:|
| Original records | 1000 | 1050 |
| Retained records | 1000 | 1000 |
| Removed records | 0 | 50 |
| Columns | 17 | 17 |
| Duplicate groups | 0 | 50 |
| Duplicate records | 0 | 100 |
| Unique records | 1000 | 950 |
| Duplicate percentage | 0.00% | 9.52% |
| Removal percentage | 0.00% | 4.76% |
| Audit entries | 0 | 50 |
| Integration status | PASS | PASS |

### Data integrity verification

| Verification | Result |
|---|---|
| Statistics reconciliation | PASS |
| Removal audit reconciliation | PASS |
| Independent pandas cross-verification | PASS |
| Source DataFrame preservation | PASS |
| Source CSV SHA-256 verification | PASS |
| Column order preservation | PASS |

## 16. Processed Dataset Export

| Attribute | Value |
|---|---|
| Source | datasets/raw/customers_dirty.csv |
| Output | datasets/processed/customers_deduplicated.csv |
| Original records | 1050 |
| Exported records | 1000 |
| Removed records | 50 |
| Output columns | 17 |
| Output size | 185466 bytes |
| CSV round-trip verification | PASS |
| Duplicate-free output | PASS |
| Original CSV preservation | PASS |
| Git exclusion | PASS |

The exported dataset is deduplicated but may still contain
other intentionally injected data quality defects.

Deduplication does not replace cleansing or validation.

## 17. Automated Testing

Focused unit tests cover configuration, strategy registration,
exact matching, survivor selection, missing values,
case sensitivity, statistics, audit reconciliation,
source preservation, duplicate index labels, invalid
datasets and idempotency.

| Verification | Result |
|---|---|
| Focused unit tests | 29 passed |
| Focused execution time | 0.57 seconds |
| Previous regression baseline | 797 passed |
| Full regression tests | 826 passed |
| Full regression execution time | 6.40 seconds |
| Ruff formatting | 8 files compliant |
| Repository-wide Ruff lint | PASS |

No regressions were detected in the existing generator,
ingestion, profiling, cleansing or validation components.

## 18. Dependencies

No additional third-party dependencies were introduced.

The implementation uses Python standard library components
and the existing pandas dependency.

## 19. Limitations

- Matching is exact rather than similarity-based.
- Selected-column matching may discard conflicting non-key
  values without merging them.
- Missing selected matching keys are excluded from grouping.
- Audit records are not persisted automatically.
- Audit records do not provide standalone rollback.
- Processing is performed in memory.
- Large-scale performance and memory usage have not been
  benchmarked.
- Composite matching has not been independently exercised
  by a dedicated automated test.
- Automated end-to-end orchestration across all data quality
  engines is outside the current scope.
- Remote CI verification is not yet confirmed.

## 20. Conclusion

DD-006 introduces configurable and deterministic duplicate
detection and removal to DataDuck.

The implementation successfully identified and removed all
50 injected duplicate records from the synthetic dirty
customer dataset while preserving the original source.

All 29 focused unit tests and 826 full regression tests
passed successfully.

The feature is ready for source control review and
pull request submission.
