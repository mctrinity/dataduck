# DD-004 - Data Cleansing Engine

## 1. Overview

The DataDuck cleansing engine provides configurable, rule-driven
data standardization and normalization while preserving the original
dataset and maintaining transformation-level auditability.

## 2. Objectives

- Execute configurable cleansing rules in a deterministic order.
- Preserve the original dataset.
- Preserve dataset dimensions, column order and row index.
- Preserve missing values and empty strings.
- Record individual transformation events.
- Provide rule-level and dataset-level execution statistics.
- Integrate with the ingestion and profiling engines.

## 3. Architecture

### Processing Workflow

```mermaid
flowchart TD
    A[Raw CSV Dataset] --> B[CSV Ingestion]
    B --> C[Initial Dataset Profiling]
    B --> D[Cleansing Engine]
    E[JSON Rule Configuration] --> F[Configuration Validation]
    F --> G[Transformation Registry]
    G --> D
    D --> H[Cleansed Dataset]
    D --> I[Transformation Audit]
    D --> J[Execution Statistics]
    H --> K[Post-cleansing Profiling]
    H --> L[CSV Export]
```

### Module Structure

| Module | Responsibility |
| --- | --- |
| config.py | Configuration loading and validation |
| engine.py | Sequential cleansing execution |
| exceptions.py | Cleansing-specific exceptions |
| models.py | Configuration, result and audit models |
| registry.py | Transformation registration and resolution |
| transformations.py | Individual transformation functions |

## 4. Supported Transformations

| Operation | Description |
| --- | --- |
| trim_whitespace | Remove leading and trailing whitespace |
| collapse_whitespace | Normalize consecutive whitespace |
| uppercase | Convert text to uppercase |
| lowercase | Convert text to lowercase |
| title_case | Convert text to title case |
| remove_characters | Remove specified characters |
| replace_text | Replace specified text |
| regex_replace | Apply regular expression replacement |
| normalize_email_domain | Normalize email domain capitalization |
| normalize_unicode | Apply Unicode normalization |

## 5. Configuration

Cleansing rules are defined in JSON configuration files.

Default customer configuration:

`configs/rules/customer_cleansing.json`

Rules execute sequentially in their configured order.

### Example

```json
{
  "name": "customer_cleansing",
  "rules": [
    {
      "column": "first_name",
      "operation": "trim_whitespace"
    },
    {
      "column": "first_name",
      "operation": "title_case"
    }
  ]
}
```

## 6. Usage

```python
from backend.ingestion.reader import read_csv
from backend.cleansing.config import load_config
from backend.cleansing.engine import cleanse

ingested = read_csv("datasets/raw/customers_dirty.csv")

config = load_config(
    "configs/rules/customer_cleansing.json"
)

result = cleanse(ingested.dataframe, config)

print(result.statistics)

result.dataframe.to_csv(
    "datasets/processed/customers_cleansed.csv",
    index=False,
    encoding="utf-8",
)
```

## 7. Data Integrity

The cleansing engine operates on a deep copy of the input DataFrame.

The original dataset remains unchanged.

Missing values and empty strings are skipped during transformation.

Invalid configurations, unsupported operations and invalid datasets
are rejected through dedicated exceptions.

## 8. Auditability

Each transformation event records:

- Rule index
- Row position
- Column name
- Transformation operation
- Original value before the operation
- Cleansed value after the operation

Multiple transformation events may occur on the same cell.

Changed cell and record counts represent distinct cells and records
affected during execution, not necessarily net differences between
the original and final datasets.

Audit records may contain sensitive values when processing real
datasets. Production access controls and retention policies will
be required before handling confidential data.

## 9. Integration Verification

Verification date: December 12, 2026

### Source Dataset

`datasets/raw/customers_dirty.csv`

### Output Dataset

`datasets/processed/customers_cleansed.csv`

### Execution Results

| Metric | Result |
| --- | ---: |
| Records processed | 1,050 |
| Columns | 17 |
| Rules configured | 10 |
| Rules executed | 10 |
| Cell evaluations | 10,500 |
| Null evaluations skipped | 0 |
| Empty evaluations skipped | 97 |
| Transformation events | 97 |
| Distinct changed cells | 96 |
| Changed records | 93 |
| Unchanged records | 957 |
| Records affected | 8.86% |

### Rule Execution Results

| Column | Operation | Changes |
| --- | --- | ---: |
| first_name | trim_whitespace | 13 |
| first_name | title_case | 19 |
| last_name | trim_whitespace | 9 |
| last_name | title_case | 26 |
| address_line_1 | trim_whitespace | 6 |
| address_line_1 | collapse_whitespace | 0 |
| city | trim_whitespace | 13 |
| county | trim_whitespace | 11 |
| postcode | uppercase | 0 |
| email | normalize_email_domain | 0 |
| **Total** | | **97** |

### Profiling Comparison

| Metric | Before | After |
| --- | ---: | ---: |
| Records | 1,050 | 1,050 |
| Columns | 17 | 17 |
| Missing cells | 2,325 | 2,325 |
| Completeness | 86.97% | 86.97% |
| Duplicate count | 50 | 50 |

Completeness and duplicate counts remain unchanged because
missing-value remediation and deduplication are outside the
current cleansing scope.

### Data Integrity Verification

| Verification | Result |
| --- | --- |
| Original source SHA-256 hash | PASS |
| Original DataFrame preservation | PASS |
| Dataset dimensions | PASS |
| Column order | PASS |
| Row index | PASS |
| CSV export | PASS |

Integration verification: PASS.

## 10. Testing

| Test Suite | Passed |
| --- | ---: |
| Cleansing configuration | 94 |
| Cleansing transformations | 109 |
| Transformation registry | 46 |
| Cleansing engine | 5 |
| Total cleansing tests | 254 |
| Full project regression suite | 680 |

Full regression execution time: 4.39 seconds.

Testing follows a risk-based approach, prioritizing data integrity,
transformation correctness and regression prevention.

### Validation Commands

```powershell
python -m pytest -q
python -m ruff check .
```

## 11. Current Scope and Limitations

DD-004 focuses on configurable text normalization.

The following capabilities are outside the current scope:

- Missing-value remediation
- Exact and fuzzy deduplication
- Dictionary-based standardization
- Persistent audit storage
- API integration
- Distributed processing
- Large-scale performance benchmarking

Title-case conversion is generic and may require additional
domain-specific rules for personal names and business names.

CSV export was verified during integration execution. Export
round-trip equivalence has not been independently verified.

## 12. Data Privacy

Development and integration verification use synthetic customer data.

Generated raw and processed datasets are excluded from version
control through the project .gitignore configuration.

## 13. Implementation Status

| Activity | Status |
| --- | --- |
| Implementation | COMPLETE |
| Unit testing | PASS |
| Regression testing | PASS |
| Integration verification | PASS |
| Documentation | COMPLETE |
| Pull request and merge | PENDING |

---

DataDuck - Get your data in a row.
