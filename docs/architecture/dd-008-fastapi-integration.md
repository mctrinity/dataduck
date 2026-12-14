# DD-008 — FastAPI Service Integration

## 1. Overview

The DataDuck FastAPI Service provides a versioned REST API that
exposes the existing data processing and pipeline orchestration
engines through a standardized application interface.

The service supports:

- CSV dataset upload and validation
- Dataset metadata retrieval
- Approved pipeline discovery
- Synchronous pipeline execution
- Execution metadata retrieval
- JSON execution report downloads
- Processed CSV dataset downloads
- Application health and readiness monitoring
- Interactive OpenAPI documentation

The implementation reuses the existing processing engines without
modifying their implementations.

## 2. Objectives

- Establish a standardized API interface for DataDuck.
- Separate HTTP handling from data processing logic.
- Support configuration-driven pipeline execution.
- Preserve uploaded source datasets.
- Provide consistent request and response contracts.
- Enforce dataset integrity verification.
- Implement controlled local filesystem storage.
- Provide predictable and sanitized error responses.
- Establish a foundation for future frontend integration.
- Prepare for database and object storage integration.

## 3. Architecture

```mermaid
flowchart TD
    A[API Client / Swagger UI] --> B[Request Size Middleware]
    B --> C[FastAPI Application]
    C --> D[API Routes]
    D --> E[Pydantic Schemas]
    D --> F[Dataset Service]
    D --> G[Pipeline Service]
    F --> H[CSV Ingestion Engine]
    F --> I[Local Storage]
    G --> F
    G --> J[Pipeline Orchestration Engine]
    J --> K[Profiling Engine]
    J --> L[Cleansing Engine]
    J --> M[Deduplication Engine]
    J --> N[Validation Engine]
    J --> O[Execution Artifacts]
    G --> I
    C --> P[Centralized Error Handlers]
```

The API layer is responsible for HTTP request handling, validation,
service coordination and response serialization.

The existing processing engines remain independent of FastAPI.

The service layer coordinates processing operations and storage
without introducing HTTP-specific dependencies into the engines.

## 4. Component Structure

```text
backend/
  api/
    __init__.py
    config.py
    error_handlers.py
    exceptions.py
    main.py
    middleware.py
    routes/
      __init__.py
      datasets.py
      executions.py
      health.py
      info.py
      pipelines.py
    schemas/
      __init__.py
      datasets.py
      errors.py
      executions.py
      pipelines.py
      system.py
    services/
      __init__.py
      dataset_service.py
      pipeline_service.py
    storage/
      __init__.py
      local.py

tests/
  api/
    conftest.py
    test_datasets.py
    test_executions.py
    test_security.py
    test_system.py

datasets/
  uploads/
    .gitkeep
```

| Component | Responsibility |
|---|---|
| main.py | Application factory and lifecycle management |
| config.py | Application configuration and storage paths |
| middleware.py | HTTP request size enforcement |
| exceptions.py | API-specific exception definitions |
| error_handlers.py | Centralized HTTP error translation |
| routes/ | HTTP endpoint definitions |
| schemas/ | Pydantic request and response contracts |
| dataset_service.py | Dataset upload, retrieval and integrity |
| pipeline_service.py | Pipeline execution and artifact management |
| local.py | Controlled local filesystem operations |
| tests/api/ | Automated API integration and security tests |

## 5. Dependency Management

The API integration introduces the following direct dependencies.

| Dependency | Version | Purpose |
|---|---|---|
| FastAPI | 0.168.0 | REST API framework |
| Uvicorn | 0.56.0 | ASGI application server |
| python-multipart | 0.0.34 | Multipart file upload handling |
| Pydantic | 2.14.4 | Request and response validation |
| HTTPX | 0.29.0 | Development and API integration testing |

Existing data processing dependencies remain unchanged.

Runtime dependencies are declared in requirements.txt.

Development dependencies are declared in requirements-dev.txt.

The resolved dependency inventory is maintained in
requirements-lock.txt.

Dependency verification confirmed:

- No broken package requirements.
- Installed package versions match the lock file.
- No existing dependency upgrades were required.
- No known vulnerabilities were reported by pip-audit
  during the implementation assessment.

The vulnerability assessment reflects the advisory information
available at the time of execution.

It does not establish package provenance or guarantee the
absence of undisclosed vulnerabilities.

Cryptographic dependency hash pinning is deferred to the
CI/CD implementation milestone.

## 6. Application Configuration

| Setting | Value |
|---|---|
| Application name | DataDuck |
| Application version | 0.1.0 |
| API version | v1 |
| API prefix | /api/v1 |
| Development host | 127.0.0.1 |
| Development port | 8000 |
| Maximum dataset size | 10 MiB |
| Maximum HTTP request size | 11 MiB |
| Upload chunk size | 1 MiB |
| Supported dataset format | CSV |
| Execution mode | Synchronous |
| Storage backend | Local filesystem |

The application factory creates and configures the FastAPI
application, registers middleware and error handlers, and
includes the API routers.

Application startup initializes the required storage directories.

Application shutdown is recorded through standard application
logging.

## 7. API Endpoint Contracts

| Method | Endpoint | Success Status |
|---|---|---|
| GET | /health | 200 |
| GET | /ready | 200 |
| GET | /api/v1/info | 200 |
| POST | /api/v1/datasets | 201 |
| GET | /api/v1/datasets/{dataset_id} | 200 |
| GET | /api/v1/pipelines | 200 |
| POST | /api/v1/executions | 201 |
| GET | /api/v1/executions/{execution_id} | 200 |
| GET | /api/v1/executions/{execution_id}/report | 200 |
| GET | /api/v1/executions/{execution_id}/dataset | 200 |

System health endpoints remain outside the versioned API prefix.

Business endpoints are grouped under /api/v1.

Request and response contracts are defined using Pydantic models.

Unexpected request fields are rejected by the applicable schemas.

## 8. Health and Readiness

### 8.1 Liveness

The /health endpoint confirms that the application can respond
to HTTP requests.

Example response:

```json
{
  "status": "ok"
}
```

Liveness does not depend on storage availability.

### 8.2 Readiness

The /ready endpoint verifies:

- Upload directory availability.
- Processed directory availability.
- Execution directory availability.
- Pipeline configuration directory availability.
- Upload directory write access.
- Processed directory write access.
- Execution directory write access.
- Approved pipeline configuration validity.

Successful readiness checks return HTTP 200.

Failed readiness checks return HTTP 503.

Readiness does not guarantee sufficient storage capacity,
processing performance or successful execution of every
pipeline configuration.

## 9. Dataset Upload and Management

### 9.1 Upload Lifecycle

```mermaid
flowchart TD
    A[Multipart CSV Upload] --> B[Request Size Validation]
    B --> C[Filename Validation]
    C --> D[Generate Dataset UUID]
    D --> E[Create Storage Directory]
    E --> F[Write Uploaded Dataset]
    F --> G[CSV Ingestion Validation]
    G --> H[Generate Dataset Metadata]
    H --> I[Persist Metadata]
    I --> J[Return HTTP 201]
    F --> K[Failure Cleanup]
    G --> K
    H --> K
    I --> K
```

The upload service accepts CSV files through multipart form data.

Uploaded filenames are normalized to remove directory components.

A server-generated Universally Unique Identifier (UUID) is used
as the dataset identifier.

The original uploaded bytes are preserved without transformation.

CSV validation is performed using the existing lossless ingestion
engine.

Invalid uploads are rejected, and incomplete storage directories
are removed on a best-effort basis.

### 9.2 Dataset Metadata

Dataset metadata includes:

- Dataset identifier.
- Original normalized filename.
- Upload timestamp in UTC.
- File size in bytes.
- Character encoding.
- CSV delimiter.
- Row count.
- Column count.
- Column names.
- SHA-256 checksum.

Metadata is persisted independently of the original dataset.

### 9.3 Dataset Integrity

The SHA-256 checksum is calculated during dataset ingestion.

Before pipeline execution, the stored dataset checksum is
recalculated and compared with the recorded checksum.

A mismatch prevents pipeline processing.

Checksum verification detects dataset modifications but does not
provide cryptographic authentication against an attacker capable
of modifying both the dataset and its metadata.

## 10. Pipeline Discovery and Execution

### 10.1 Approved Pipeline Configurations

The API exposes only server-approved pipeline configurations.

The initial approved configuration is:

| Pipeline ID | Configuration |
|---|---|
| customer_pipeline | configs/pipelines/customer_pipeline.json |

Clients cannot supply arbitrary configuration file paths.

The approved pipeline identifier is resolved by the service layer.

### 10.2 Execution Request

Example request:

```json
{
  "dataset_id": "550e8400-e29b-41d4-a716-446655440000",
  "pipeline_id": "customer_pipeline"
}
```

The request identifies an existing uploaded dataset and an
approved pipeline configuration.

The service overrides the pipeline input and output locations
with controlled storage paths.

### 10.3 Execution Lifecycle

```mermaid
flowchart TD
    A[Execution Request] --> B[Validate Request]
    B --> C[Load Approved Pipeline]
    C --> D[Retrieve Dataset Metadata]
    D --> E[Verify Dataset Checksum]
    E --> F[Prepare Execution Configuration]
    F --> G[Run Pipeline Engine]
    G --> H[Export Execution Artifacts]
    H --> I[Persist Execution Metadata]
    I --> J[Return Execution Response]
```

The pipeline executes synchronously.

The existing pipeline engine remains responsible for stage
execution, validation policies, statistics and artifact generation.

Each execution receives a unique execution identifier.

### 10.4 Execution Status

| Status | Description |
|---|---|
| completed | Processing completed without validation violations |
| completed_with_violations | Processing completed with validation violations |
| failed | Processing or output generation failed |

Validation violations are business results and do not
automatically represent HTTP request failures.

A completed execution with violations may still produce a
processed dataset and execution report.

### 10.5 Execution Statistics

Execution metadata includes:

- Original and final record counts.
- Column count.
- Configured stage count.
- Completed stage count.
- Skipped stage count.
- Failed stage count.
- Pending stage count.
- Validation violation count.
- Removed record count.
- Record removal percentage.
- Processing duration.
- Artifact availability.

Processing duration excludes output export operations.

The duration scope is explicitly identified as:

```text
processing_excluding_output_export
```

## 11. Local Storage Architecture

Uploaded datasets are stored using the following structure:

```text
datasets/
  uploads/
    <dataset_id>/
      dataset.csv
      metadata.json
```

Pipeline execution artifacts are stored separately:

```text
datasets/
  processed/
    api/
      <execution_id>/
        dataset.csv
        report.json
        metadata.json
```

Dataset and execution identifiers are generated by the server.

The local storage layer restricts permitted filenames to:

- dataset.csv
- metadata.json
- report.json

Storage operations validate paths against the configured root.

Metadata writes use temporary files followed by replacement
of the destination file.

Individual artifact writes are atomic where supported by the
underlying filesystem.

Multi-artifact persistence is not transactional.

Storage cleanup is performed on a best-effort basis.

Uploaded datasets and generated execution artifacts are excluded
from Git version control.

Only the required directory placeholder is tracked.

## 12. Artifact Downloads

The API provides separate endpoints for execution reports and
processed datasets.

| Artifact | Content Type | Filename |
|---|---|---|
| Execution report | application/json | {execution_id}-report.json |
| Processed dataset | text/csv | {execution_id}-dataset.csv |

Download responses include attachment content disposition headers.

Artifact availability is verified against stored files.

Missing artifacts return a standardized HTTP 404 response.

The processed dataset is available for successful executions
when dataset export completes successfully.

Raw audit details are disabled by default.

Disabling raw audit details does not anonymize the processed
dataset or guarantee that all report metadata is non-sensitive.

## 13. Security Controls

### 13.1 Request Size Enforcement

The maximum dataset upload size is 10 MiB.

The maximum HTTP request body size is 11 MiB.

The additional allowance accommodates multipart form overhead.

Request size middleware validates the declared content length
and monitors received request body bytes.

Requests exceeding the configured limit return HTTP 413.

The middleware buffers accepted request bodies in memory.

These limits are configuration safeguards and have not been
established through production capacity benchmarking.

### 13.2 Input Validation

The API validates:

- Dataset identifiers.
- Execution identifiers.
- Pipeline identifiers.
- Uploaded filenames.
- CSV dataset structure.
- Request body fields.
- Request body size.
- Uploaded dataset size.

Only approved pipeline identifiers are accepted.

Clients cannot specify arbitrary input or output paths.

### 13.3 Storage Protection

Storage protection includes:

- Server-generated UUID identifiers.
- Restricted storage filenames.
- Storage root containment checks.
- Resolved path validation.
- Dataset checksum verification.
- Temporary metadata files.
- Best-effort failure cleanup.

These controls assume a trusted local storage environment.

They are not intended to protect against privileged local
filesystem manipulation or all filesystem race conditions.

### 13.4 Error Sanitization

Centralized exception handlers translate internal errors into
standardized HTTP responses.

Internal exception details are not included in client-facing
error messages.

Application debug mode is disabled.

### 13.5 Data Privacy

Development and testing use synthetic or appropriately licensed
public datasets.

Confidential customer data is not permitted.

Raw audit details are excluded from API-generated execution
reports by default.

The service does not currently implement authentication,
authorization or transport encryption.

The application is intended for local development use only.

## 14. Error Handling

All standardized API errors use the following response structure:

```json
{
  "detail": "Error description."
}
```

| HTTP Status | Description |
|---|---|
| 400 | Empty upload or invalid HTTP request |
| 404 | Requested resource or pipeline unavailable |
| 413 | Dataset or request exceeds the configured limit |
| 415 | Unsupported uploaded file type |
| 422 | Invalid dataset or request validation failure |
| 500 | Internal processing, integrity or storage failure |
| 503 | Application readiness check failed |

Readiness failures use the readiness response schema rather
than the generic error response schema.

Unexpected internal errors return:

```json
{
  "detail": "Internal server error."
}
```

Internal errors are logged without exposing diagnostic
information in the HTTP response.

## 15. Interactive API Documentation

FastAPI generates interactive documentation from the registered
routes and Pydantic schemas.

| Interface | URL |
|---|---|
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI specification | http://127.0.0.1:8000/openapi.json |

Swagger UI supports interactive dataset uploads, pipeline
execution, metadata retrieval and artifact downloads.

## 16. Local Development

Activate the existing Python virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the development dependencies when required:

```powershell
python -m pip install -r requirements-dev.txt
```

Start the development server:

```powershell
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Open Swagger UI:

```text
http://127.0.0.1:8000/docs
```

Stop the development server using Ctrl+C.

The reload option is intended for development use.

The application should not be exposed to external networks
without additional security and deployment controls.

## 17. End-to-End Integration Verification

Integration verification was completed on December 14, 2026.

The existing synthetic customer dataset was uploaded and
processed through the approved customer pipeline.

### 17.1 Execution Summary

| Metric | Result |
|---|---|
| Pipeline | customer_pipeline |
| Execution status | completed_with_violations |
| Original records | 1,050 |
| Final records | 1,000 |
| Columns | 17 |
| Configured stages | 5 |
| Completed stages | 5 |
| Failed stages | 0 |
| Skipped stages | 0 |
| Removed records | 50 |
| Record removal percentage | 4.76% |
| Validation violations | 200 |
| Processing duration | 0.526424 seconds |
| JSON report size | 30,006 bytes |
| CSV dataset size | 185,266 bytes |

The pipeline completed successfully with validation violations.

The reported duration represents one local execution and
does not constitute a performance benchmark.

### 17.2 Endpoint Verification

| Verification | Result |
|---|---|
| Application startup | PASS |
| Health endpoint | PASS |
| Readiness endpoint | PASS |
| Application information | PASS |
| Dataset upload | PASS |
| Dataset metadata retrieval | PASS |
| Approved pipeline discovery | PASS |
| Pipeline execution | PASS |
| Execution metadata retrieval | PASS |
| Report download | PASS |
| Dataset download | PASS |

All ten API endpoints were verified during implementation.

Swagger download responses returned the expected HTTP status,
content types, attachment filenames and artifact sizes.

Artifact content equality was independently verified during
earlier integration checks and automated API testing.

## 18. Automated Testing

The API test suite uses:

- Pytest.
- HTTPX AsyncClient.
- HTTPX ASGITransport.
- Isolated temporary storage.
- Synthetic CSV fixtures.
- Temporary configuration overrides.
- Explicit application lifecycle testing.

A running Uvicorn server is not required.

### 18.1 Focused API Tests

| Test Module | Tests Passed |
|---|---:|
| test_system.py | 5 |
| test_datasets.py | 7 |
| test_executions.py | 4 |
| test_security.py | 5 |
| Total | 21 |

The consolidated API test suite completed in 0.95 seconds.

The tests verify:

- Application health and readiness.
- Storage initialization.
- Dataset upload and metadata persistence.
- Dataset checksum consistency.
- Invalid upload rejection.
- Upload size enforcement.
- Approved pipeline discovery.
- Pipeline execution and persistence.
- Artifact download content integrity.
- Original dataset preservation.
- Dataset tampering detection.
- Request size enforcement.
- Invalid request rejection.
- Sanitized error responses.

Run the focused API tests:

```powershell
python -m pytest tests/api -v
```

### 18.2 Full Regression

| Metric | Result |
|---|---:|
| Existing processing engine tests | 837 |
| New API tests | 21 |
| Total regression tests | 858 |
| Passed | 858 |
| Failed | 0 |
| Execution duration | 6.56 seconds |

Run the complete regression suite:

```powershell
python -m pytest -q
```

No functional regressions were observed.

## 19. Code Quality Verification

| Verification | Result |
|---|---|
| Ruff linting | PASS |
| Python source formatting | PASS |
| Python compilation | PASS |
| Dependency consistency | PASS |
| Dependency lock comparison | PASS |
| Full regression suite | PASS |

A total of 96 Python source files passed formatting verification.

Verification commands:

```powershell
python -m ruff check .
python -m ruff format --check backend generator tests
python -m compileall -q backend generator tests
python -m pip check
```

Existing Markdown formatting discrepancies in earlier
architecture documents remain outside the DD-008 scope.

Verification was performed in the local development environment.

Remote continuous integration is not yet configured.

## 20. Design Decisions

| Decision | Rationale |
|---|---|
| FastAPI application factory | Support isolated application testing |
| Versioned business endpoints | Establish a stable API namespace |
| Pydantic schemas | Define explicit API contracts |
| Separate service layer | Keep HTTP and processing logic independent |
| Local filesystem storage | Minimize infrastructure dependencies |
| Server-generated UUIDs | Provide independent resource identifiers |
| Approved pipeline registry | Prevent arbitrary configuration selection |
| Synchronous execution | Establish a simpler initial integration |
| SHA-256 verification | Detect stored dataset modifications |
| Centralized error handlers | Provide consistent sanitized responses |
| HTTPX ASGITransport | Test API without an external server |
| Disabled raw audit details | Reduce unnecessary data exposure |

The implementation prioritizes incremental development,
maintainability and separation of responsibilities.

## 21. Known Limitations

The current implementation does not provide:

- Authentication or role-based authorization.
- Transport Layer Security (TLS) termination.
- Cross-origin frontend integration.
- Database-backed metadata persistence.
- Object storage integration.
- Asynchronous background processing.
- Distributed execution workers.
- Execution cancellation or automatic retries.
- Dataset deletion or automated retention policies.
- Rate limiting or concurrency controls.
- Production capacity benchmarking.
- Distributed tracing or application metrics.
- Transactional multi-artifact persistence.
- Comprehensive penetration testing.
- Cryptographically hash-pinned dependencies.

The request middleware buffers accepted requests in memory.

The processing engines operate on in-memory datasets.

Readiness checks do not establish production capacity or
validate every downstream processing dependency.

The local filesystem implementation assumes trusted storage
directories and does not eliminate all filesystem race conditions.

The service is a development foundation and is not considered
production-ready.

## 22. Future Integration Roadmap

| Milestone | Planned Capability |
|---|---|
| DD-009 | PostgreSQL integration |
| DD-010 | MinIO / S3 object storage integration |
| DD-011 | RabbitMQ asynchronous processing |
| DD-012 | React frontend integration |
| DD-013 | Docker containerization |
| DD-014 | CI/CD pipeline implementation |
| DD-015 | Kubernetes deployment |
| DD-016 | Observability integration |
| DD-017 | Infrastructure as Code |

Authentication, authorization and deployment security controls
must be addressed before external service exposure.

Future milestones may refine the existing service and storage
interfaces as infrastructure capabilities are introduced.

## 23. Acceptance Summary

| Acceptance Criterion | Status |
|---|---|
| FastAPI application foundation | PASS |
| Versioned API endpoints | PASS |
| Request and response schemas | PASS |
| Health and readiness endpoints | PASS |
| Dataset upload and retrieval | PASS |
| Approved pipeline discovery | PASS |
| Pipeline execution integration | PASS |
| Execution metadata persistence | PASS |
| Artifact downloads | PASS |
| Dataset integrity verification | PASS |
| Request size enforcement | PASS |
| Centralized error handling | PASS |
| Swagger UI integration | PASS |
| Focused API automated tests | PASS |
| Full regression suite | PASS |
| Code quality verification | PASS |
| Dependency consistency | PASS |

DD-008 establishes the initial DataDuck application service
layer and prepares the platform for persistent database,
object storage, asynchronous processing and frontend
integration.

---

Implementation verification date: December 14, 2026.
