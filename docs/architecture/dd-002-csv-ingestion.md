# DD-002 - CSV Dataset Ingestion

## Overview

The DataDuck CSV ingestion engine loads generic CSV datasets
while preserving original field values and source file integrity.

## Implementation

| File | Responsibility |
|---|---|
| backend/__init__.py | Backend package initialization |
| backend/ingestion/__init__.py | Ingestion package initialization |
| backend/ingestion/reader.py | CSV parsing and structural validation |
| backend/ingestion/models.py | Dataset metadata and ingestion result |
| backend/ingestion/exceptions.py | Custom ingestion exceptions |
| tests/test_ingestion.py | Automated ingestion tests |

## Features

- Generic CSV dataset ingestion.
- Configurable encoding and delimiter.
- Header and record structure validation.
- Original string value preservation.
- Immutable dataset metadata.
- SHA-256 source file fingerprint.
- Custom exception handling.
- Non-destructive source file processing.

## Supported Formats

Validated encodings:

- UTF-8
- UTF-8-SIG
- Windows-1252
- Latin-1
- UTF-16

Validated delimiters:

- Comma
- Semicolon
- Tab
- Pipe

Supported CSV features:

- Quoted fields
- Escaped double quotes
- Multiline fields
- LF, CRLF and CR line endings
- Single-column and single-record datasets

## Processing Workflow

1. Validate ingestion parameters.
2. Read source file bytes.
3. Decode source content.
4. Validate CSV headers.
5. Parse and validate records.
6. Construct a Pandas DataFrame.
7. Generate dataset metadata.
8. Calculate SHA-256 fingerprint.
9. Return the ingestion result.

## Data Preservation Policy

Ingestion must not perform cleansing, normalization,
deduplication or automatic data type conversion.

Leading zeros, whitespace, empty fields, duplicate records
and literal values such as NULL, NA and NaN remain unchanged.

Source files must not be modified during ingestion.

## Dataset Metadata

- Filename
- File size in bytes
- Configured encoding
- Configured delimiter
- Record count
- Column count
- Column names
- SHA-256 fingerprint

## Exception Handling

| Exception | Description |
|---|---|
| IngestionError | Base ingestion exception |
| DatasetFileError | Source file access failure |
| DatasetEncodingError | Encoding or decoding failure |
| DatasetFormatError | Malformed CSV structure |
| DatasetHeaderError | Blank or duplicate column names |
| DatasetEmptyError | Empty or header-only dataset |

## Functional Validation

Validation date: 2026-11-30

| Metric | Clean Dataset | Dirty Dataset |
|---|---:|---:|
| Records | 1000 | 1050 |
| Columns | 17 | 17 |
| Empty fields | 2113 | 2325 |
| Exact duplicates | 0 | 50 |
| DataFrame memory usage in bytes | 1001214 | 1050185 |
| Column preservation | PASS | PASS |
| Original field preservation | PASS | PASS |
| String type preservation | PASS | PASS |
| SHA-256 verification | PASS | PASS |
| Source file integrity | PASS | PASS |

## Automated Test Results

| Category | Tests | Result |
|---|---:|---|
| Successful ingestion | 5 | PASS |
| Value preservation | 18 | PASS |
| Encoding | 12 | PASS |
| Delimiters | 12 | PASS |
| Quoted fields and line endings | 6 | PASS |
| Invalid datasets | 15 | PASS |
| Metadata and integrity | 5 | PASS |
| Total ingestion tests | 73 | PASS |
| Existing generator tests | 128 | PASS |
| Full regression suite | 201 | PASS |

Ingestion test execution time: 0.81 seconds.

Full regression execution time: 3.50 seconds.

Test collection independently verified: 201 tests.

## Code Quality Validation

- Ruff lint: PASS
- Ruff formatting: PASS (18 files)
- Dependency consistency: PASS
- Regression testing: PASS

## Known Limitations

- Entire source files are loaded into memory.
- Automatic encoding and delimiter detection are not implemented.
- Empty and header-only datasets are rejected.
- Duplicate header validation is case-sensitive.
- CSV parsing follows Python csv module behavior and limitations.
- Python CSV field size limits apply.
- Incorrect encoding or delimiter selection may not always be detected.
- Large-file performance has not been benchmarked.
- Cross-platform validation outside Windows remains pending.
- Code coverage percentage has not yet been measured.
- Asynchronous ingestion is deferred to a future release.

## Acceptance Criteria

- [x] Generic CSV ingestion implemented.
- [x] Configurable encoding and delimiter support.
- [x] Original field values preserved.
- [x] Header and structural validation implemented.
- [x] Dataset metadata generated.
- [x] SHA-256 fingerprint generated.
- [x] Source file integrity verified.
- [x] Custom ingestion exceptions implemented.
- [x] All 73 ingestion tests passed.
- [x] All 201 regression tests passed.
- [x] Code quality checks passed.

## Next Development Phase

DD-003 - Dataset Profiling Engine.

The profiling engine will consume the DataFrame produced by
DD-002 and identify dataset characteristics and potential
data quality issues without modifying the original data.
