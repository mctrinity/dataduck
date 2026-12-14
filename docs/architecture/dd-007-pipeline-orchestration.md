# DD-007 — Data Pipeline Orchestration Engine

## 1. Overview

The DataDuck Pipeline Orchestration Engine provides a configurable,
sequential execution framework that integrates the existing data
processing engines into a unified workflow.

The pipeline supports:

- Lossless CSV ingestion
- Dataset profiling
- Data cleansing
- Data deduplication
- Data validation
- Consolidated execution reporting
- Processed dataset export

The orchestration layer reuses existing processing engines without
modifying their implementations or introducing new dependencies.

## 2. Objectives

- Automate multi-stage data processing workflows.
- Support configuration-driven execution.
- Preserve the original source dataset.
- Provide consistent execution statistics.
- Support configurable validation failure policies.
- Generate consolidated execution reports.
- Handle technical and output failures predictably.
- Exclude raw audit details from reports by default.

## 3. Architecture

```mermaid
flowchart TD
    A[Pipeline Configuration] --> B[Configuration Validation]
    B --> C[Dependency Preflight]
    C --> D[CSV Ingestion]
    D --> E[Initial Profiling]
    E --> F[Data Cleansing]
    F --> G[Data Deduplication]
    G --> H[Data Validation]
    H --> I[Final Profiling]
    I --> J[Output Generation]
    J --> K[Processed Dataset]
    J --> L[Execution Report]
```

The diagram represents the default customer pipeline.
Processing stages may be reordered, repeated, or disabled through
configuration.

CSV ingestion is mandatory and precedes all configured stages.

The synthetic data generator remains independent of the pipeline.

## 4. Component Structure

```text
backend/
  pipeline/
    __init__.py
    config.py
    engine.py
    exceptions.py
    models.py
    registry.py
    reporting.py

configs/
  pipelines/
    customer_pipeline.json

tests/
  pipeline/
    test_pipeline.py
```

| Component | Responsibility |
|---|---|
| config.py | Configuration parsing and validation |
| engine.py | Sequential pipeline execution |
| exceptions.py | Pipeline exception hierarchy |
| models.py | Configuration and execution data models |
| registry.py | Processing stage registration and adapters |
| reporting.py | Dataset export and report generation |
| __init__.py | Public pipeline interface |

## 5. Configuration Management

Pipeline configurations are defined using JSON.

The configuration contains four primary sections:

- Pipeline name
- Input configuration
- Ordered processing stages
- Output configuration

Configuration validation includes:

- Required and unsupported fields
- Supported stage types
- Unique stage names
- Strict Boolean values
- Valid input delimiters
- Non-negative profiling limits
- Stage-specific configuration requirements
- Supported validation policies
- Valid path values

Directly constructed Python configuration objects are also
validated through the same configuration parsing mechanism.

Relative paths are resolved against the current working directory.

An empty stage list is supported for ingestion-only execution.

### 5.1. Dependency Preflight

Before execution, the pipeline verifies:

- Source dataset existence
- Source dataset file type
- Supported processing stages
- Required rule configuration files
- Rule configuration file existence

Disabled stages do not require rule configuration files.

Rule configuration contents are validated by the corresponding
processing engines during stage execution.

Invalid pipeline configurations and missing dependencies raise
PipelineConfigurationError before execution begins.

## 6. Stage Registry

The pipeline supports four registered processing stage types.

| Stage | Processing engine |
|---|---|
| profiling | Dataset profiling engine |
| cleansing | Data cleansing engine |
| deduplication | Data deduplication engine |
| validation | Data validation engine |

Stage adapters provide a consistent execution interface and
normalize engine-specific statistics into pipeline stage results.

The registry is exposed as an immutable mapping.

Profiling and validation do not modify the working dataset.

Cleansing and deduplication return updated DataFrames that become
the input to subsequent stages.

## 7. Execution Model

Pipeline execution is synchronous and sequential.

Each execution receives a unique UUID.

Execution metadata includes:

- Execution identifier
- Pipeline name
- UTC processing timestamps
- Processing duration
- Source dataset metadata
- Source SHA-256 checksum
- Stage execution results
- Consolidated statistics
- Output artifact paths
- Error information

### 7.1. Pipeline Status

| Status | Description |
|---|---|
| pending | Execution has not started |
| running | Execution is in progress |
| completed | Processing completed without validation violations |
| completed_with_violations | Processing completed with validation violations |
| failed | Processing or output generation failed |

Pending and running are defined model states.
The synchronous execution interface returns terminal results.

### 7.2. Stage Status

| Status | Description |
|---|---|
| pending | Stage has not executed |
| running | Stage is executing |
| completed | Stage completed successfully |
| completed_with_violations | Validation stage found violations |
| failed | Stage execution failed |
| skipped | Stage is disabled |

Following a technical failure, subsequent enabled stages remain
pending. Disabled stages are recorded as skipped.

### 7.3. Validation Policies

Two validation policies are supported.

| Policy | Behavior |
|---|---|
| continue | Record violations and continue processing |
| fail | Mark the stage and pipeline failed and stop processing |

The default policy is continue.

Validation violations are data quality findings and do not
automatically indicate a technical execution failure.

Validation violation counts are cumulative across executed
validation stages.

## 8. Output Generation

Each execution uses a dedicated output directory identified
by its UUID.

```text
datasets/
  processed/
    execution-uuid/
      dataset.csv
      report.json
```

Dataset and report generation can be independently enabled
or disabled.

The processed dataset is exported using UTF-8 encoding without
DataFrame index labels.

Failed executions do not export processed datasets.

Execution reports may still be generated for failed processing
executions when report generation is enabled.

Artifacts are written to temporary files and published using
atomic file renames.

If output generation fails, the pipeline attempts to remove
partially generated artifacts and the execution directory.

Cleanup is best-effort. Filesystem permission failures may
prevent complete cleanup, but cleanup errors do not mask the
original output failure.

Artifact publication is atomic per file, not transactional
across the complete execution directory.

## 9. Consolidated Execution Report

The execution report uses JSON schema version 1.0.

Report contents include:

- Execution metadata
- Pipeline status
- Source dataset metadata
- Consolidated processing statistics
- Individual stage results
- Stage-specific statistics
- Output artifact filenames
- Error information

The report includes the following timing scope:

```text
processing_excluding_output_export
```

### 9.1. Timing Semantics

| Metric | Scope |
|---|---|
| Stage duration | Individual processing stage |
| Pipeline duration | Ingestion and processing stages |
| finished_at | Processing completion timestamp |
| Total duration in logs | Processing and artifact generation |

Configuration validation and dependency preflight occur before
the execution timer starts.

Total execution duration is recorded in the final completion log
rather than persisted in the JSON report.

## 10. Audit and Data Privacy

Raw audit details are excluded from reports by default.

Excluded information includes:

- Raw profiling top values
- Profiling top patterns
- Capitalization distributions
- Original and cleansed cell values
- Duplicate matching values and audit records
- Raw validation violation values

Detailed audit reporting can be enabled using include_audit.

Audit row positions refer to the dataset presented to the
corresponding processing stage.

Audit suppression does not anonymize the processed dataset.
Exported datasets may contain personal or sensitive information
and must be handled accordingly.

## 11. Logging and Error Handling

The pipeline uses Python standard logging.

Logging includes:

- Pipeline execution start
- Stage execution start
- Stage completion status
- Ingestion failures
- Technical stage failures
- Output generation failures
- Cleanup warnings
- Final pipeline status
- Processing and total execution duration

The final completion log is emitted after output generation.

Execution errors use sanitized descriptions rather than
including raw dataset values.

### 11.1. Exception Hierarchy

```text
PipelineError
  PipelineConfigurationError
    UnknownStageError
  PipelineExecutionError
  PipelineOutputError
  PipelineValidationPolicyError
```

Configuration failures are raised before execution.

Ingestion failures, technical stage failures, validation fail
policies, and output failures are represented by failed
pipeline results after execution begins.

## 12. Public Python Interface

```python
from backend.pipeline import load_config, run_pipeline

config = load_config("configs/pipelines/customer_pipeline.json")
result = run_pipeline(config)

print(result.status)
print(result.statistics)
print(result.dataset_path)
print(result.report_path)
```

The public interface also exposes configuration models,
execution result models, pipeline exceptions, stage discovery,
configuration parsing, and report construction.

## 13. Customer Pipeline Configuration

The default customer pipeline is defined in:

```text
configs/pipelines/customer_pipeline.json
```

The configured execution sequence is:

1. Initial profiling
2. Customer cleansing
3. Customer deduplication
4. Customer validation
5. Final profiling

The input dataset is:

```text
datasets/raw/customers_dirty.csv
```

The output root is:

```text
datasets/processed/
```

Dataset and report generation are enabled.

Detailed audit reporting is disabled.

The validation policy is continue.

Deduplication precedes validation so duplicate records do not
unnecessarily contribute to final validation violations.

## 14. End-to-End Integration Results

Integration execution date: 2026-12-14

Execution identifier:

```text
674ae458-5dca-491b-9f6b-ecf1cde3809e
```

Execution status:

```text
completed_with_violations
```

### 14.1. Execution Statistics

| Metric | Result |
|---|---:|
| Original records | 1,050 |
| Final records | 1,000 |
| Removed records | 50 |
| Removal percentage | 4.76% |
| Columns | 17 |
| Configured stages | 5 |
| Completed stages | 5 |
| Skipped stages | 0 |
| Failed stages | 0 |
| Validation violations | 200 |
| Processing duration | 0.3640 seconds |

### 14.2. Stage Performance

| Stage | Status | Duration |
|---|---|---:|
| Initial profiling | completed | 0.1394s |
| Customer cleansing | completed | 0.0347s |
| Customer deduplication | completed | 0.0154s |
| Customer validation | completed_with_violations | 0.0372s |
| Final profiling | completed | 0.1328s |

These measurements represent a single integration execution
and are not a scalability benchmark.

### 14.3. Data Quality Comparison

| Metric | Before | After |
|---|---:|---:|
| Records | 1,050 | 1,000 |
| Duplicate records | 50 | 0 |
| Missing cells | 2,325 | 2,213 |
| Completeness | 86.97% | 86.98% |
| Unique records | 1,000 | 1,000 |
| Validation violations | 314 | 200 |
| Invalid records | 272 | 186 |
| Valid records | 778 | 814 |
| Validity | 74.10% | 81.40% |

Baseline validation statistics were obtained during DD-005.

The pipeline improved record validity by 7.30 percentage points
and reduced validation violations by 36.31%.

These improvements are primarily attributable to deduplication.
They do not indicate that all missing or malformed values
were repaired.

### 14.4. Generated Artifacts

| Artifact | Size |
|---|---:|
| dataset.csv | 185,266 bytes |
| report.json | 29,954 bytes |

These artifact sizes were recorded before the final reporting
and execution logging hardening changes.

### 14.5. Integration Verification

| Verification | Result |
|---|---|
| Configuration-driven execution | PASS |
| All processing stages completed | PASS |
| Pipeline statistics reconciled | PASS |
| Duplicate records removed | PASS |
| Processed dataset exported | PASS |
| Exported dataset integrity | PASS |
| Consolidated report verified | PASS |
| Raw audit details excluded | PASS |
| Original source checksum preserved | PASS |

## 15. Implementation Hardening

Following end-to-end integration, additional hardening
was implemented:

- Validation of directly constructed configuration objects
- Safe artifact cleanup
- Cleanup failure logging
- Final completion logging after artifact generation
- Explicit processing duration scope in reports

Existing processing engine implementations remain unchanged.

## 16. Test Coverage

Eleven focused pipeline tests were implemented.

| Test scenario | Result |
|---|---|
| Successful pipeline execution | PASS |
| Disabled stage handling | PASS |
| Invalid configuration rejection | PASS |
| Missing source handling | PASS |
| Validation continue policy | PASS |
| Validation fail policy | PASS |
| Technical stage failure | PASS |
| Disabled output generation | PASS |
| Output failure and completion logging | PASS |
| Simultaneous output and cleanup failure | PASS |
| Report privacy | PASS |

Focused test execution:

```text
11 passed in 0.79s
```

## 17. Full Regression and Code Quality

| Verification | Result |
|---|---|
| Previous regression baseline | 826 tests |
| New pipeline tests | 11 tests |
| Full regression | 837 passed |
| Regression execution time | 5.32 seconds |
| Python source formatting | 68 files formatted |
| Ruff linting | PASS |
| Python compilation | PASS |

Repository-wide formatting identified existing Python code-block
formatting discrepancies in the DD-004 and DD-006 Markdown
documents.

These documents remain unchanged to preserve DD-007 scope.

Remote continuous integration results have not yet been verified.

## 18. Design Decisions

- Configuration-driven sequential execution
- Reuse of existing processing engines
- Mandatory lossless CSV ingestion
- Immutable stage registry
- Configurable stage ordering
- Configurable validation policies
- UUID-based output isolation
- Source dataset preservation
- Raw audit suppression by default
- Standard Python logging
- Best-effort output cleanup
- No additional runtime dependencies

## 19. Current Limitations

- Synchronous execution only
- In-memory DataFrame processing
- CSV input and output only
- No distributed execution
- No automatic retry mechanism
- No execution cancellation
- No persistent execution history database
- No transactional multi-artifact publication
- No automated pipeline scheduling
- No dataset anonymization
- No large-scale performance benchmark
- No API or frontend integration
- Rule configuration contents are validated during execution
- Total execution duration is available in logs only

## 20. Future Enhancements

The orchestration engine establishes the processing foundation
for subsequent DataDuck development, including:

- FastAPI service integration
- Persistent execution metadata
- Object storage integration
- Asynchronous processing
- Background job queues
- Execution history and monitoring
- Web-based pipeline configuration
- Data quality dashboards
- Containerized deployment

## 21. Conclusion

DD-007 integrates the existing DataDuck processing engines
into a reusable configuration-driven pipeline.

The implementation supports sequential processing,
consolidated statistics, configurable validation policies,
execution reporting, dataset export, and predictable
failure handling.

End-to-end integration and all 837 regression tests passed.

The pipeline provides the foundation for future API,
storage, asynchronous processing, and frontend integration.
