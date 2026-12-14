# DataDuck

**Get your data in a row.**

## Overview

DataDuck is a cloud-native data quality platform under development
that helps users profile, cleanse, validate, deduplicate and
transform datasets.

The current implementation provides a configurable data processing
engine and a versioned REST API for local development.

## Implemented Capabilities

- Configurable synthetic data generation
- Lossless CSV ingestion
- Dataset profiling and quality assessment
- Configurable cleansing rules
- Data standardization and normalization
- Configurable data validation
- Exact-match deduplication
- Configurable multi-stage pipeline orchestration
- Before-and-after dataset profiling
- Consolidated execution reports
- Processed dataset export
- REST API with FastAPI
- Dataset upload and metadata retrieval
- Approved pipeline discovery
- Synchronous pipeline execution
- Execution report and dataset downloads
- SHA-256 dataset integrity verification
- Application health and readiness monitoring
- Interactive Swagger UI documentation

## Planned Capabilities

- Interactive dataset preview
- Fuzzy deduplication
- Custom dictionaries and exclusion lists
- Database-backed metadata persistence
- Object storage integration
- Asynchronous batch processing
- Distributed processing workers
- React-based user interface
- Authentication and authorization
- Containerized deployment
- Application metrics and observability
- Automated CI/CD pipelines
- Cloud infrastructure provisioning

## Technology Stack

The following stack represents the target platform architecture.
Infrastructure and frontend components will be introduced
incrementally.

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Data Processing | Pandas |
| Database | PostgreSQL |
| Messaging | RabbitMQ |
| Object Storage | MinIO / Amazon S3 |
| Containerization | Docker |
| Orchestration | Kubernetes, OpenShift |
| Infrastructure as Code | Terraform |
| Configuration Management | Ansible |
| CI/CD | GitHub Actions, Jenkins |
| Observability | Prometheus, Grafana, Loki |
| Cloud | AWS |

## Getting Started

### Prerequisites

- Python 3.12
- Git
- PowerShell for Windows development

### Development Environment

Create a Python virtual environment:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the locked development dependencies:

```powershell
python -m pip install -r requirements-lock.txt
```

Verify dependency consistency:

```powershell
python -m pip check
```

### Start the API

Run the FastAPI development server from the project root:

```powershell
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Open Swagger UI in a browser:

http://127.0.0.1:8000/docs

### Application Interfaces

| Interface | URL |
|---|---|
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| OpenAPI schema | http://127.0.0.1:8000/openapi.json |
| Liveness | http://127.0.0.1:8000/health |
| Readiness | http://127.0.0.1:8000/ready |
| Application information | http://127.0.0.1:8000/api/v1/info |

Stop the development server using Ctrl+C.

## API Capabilities

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Application liveness |
| GET | /ready | Application readiness |
| GET | /api/v1/info | Application information |
| POST | /api/v1/datasets | Upload a CSV dataset |
| GET | /api/v1/datasets/{dataset_id} | Retrieve dataset metadata |
| GET | /api/v1/pipelines | Discover approved pipelines |
| POST | /api/v1/executions | Execute a pipeline |
| GET | /api/v1/executions/{execution_id} | Retrieve execution metadata |
| GET | /api/v1/executions/{execution_id}/report | Download execution report |
| GET | /api/v1/executions/{execution_id}/dataset | Download processed dataset |

### Basic API Workflow

1. Upload a synthetic or appropriately licensed CSV dataset.
2. Retrieve the generated dataset identifier.
3. Discover available pipeline configurations.
4. Submit a pipeline execution request.
5. Review execution status and processing statistics.
6. Download the execution report and processed dataset.

The initial approved pipeline is customer_pipeline.

Pipeline execution is synchronous.

Validation violations are reported as processing results and
do not automatically represent HTTP failures.

### Current API Limits

| Setting | Value |
|---|---|
| Supported dataset format | CSV |
| Maximum dataset upload size | 10 MiB |
| Maximum HTTP request size | 11 MiB |
| Execution mode | Synchronous |
| Storage backend | Local filesystem |
| API version | v1 |

The API is intended for local development only.

Authentication, authorization, transport encryption and production
deployment security controls are not yet implemented.

Do not expose the development server to untrusted networks.

## Architecture Documentation

| Milestone | Documentation |
|---|---|
| DD-001 | [Synthetic Data Generator](docs/architecture/dd-001-synthetic-data-generator.md) |
| DD-002 | [CSV Ingestion](docs/architecture/dd-002-csv-ingestion.md) |
| DD-003 | [Dataset Profiling](docs/architecture/dd-003-dataset-profiling.md) |
| DD-004 | [Data Cleansing](docs/architecture/dd-004-data-cleansing.md) |
| DD-005 | [Data Validation](docs/architecture/dd-005-data-validation.md) |
| DD-006 | [Data Deduplication](docs/architecture/dd-006-data-deduplication.md) |
| DD-007 | [Pipeline Orchestration](docs/architecture/dd-007-pipeline-orchestration.md) |
| DD-008 | [FastAPI Service Integration](docs/architecture/dd-008-fastapi-integration.md) |

## Testing and Code Quality

Run the complete automated test suite:

```powershell
python -m pytest -q
```

Run the focused API test suite:

```powershell
python -m pytest tests/api -v
```

Run code quality verification:

```powershell
python -m ruff check .
python -m ruff format --check backend generator tests
python -m compileall -q backend generator tests
python -m pip check
```

### Latest Verification Results

Verification date: December 14, 2026.

| Metric | Result |
|---|---:|
| Existing processing engine tests | 837 |
| API integration and security tests | 21 |
| Total automated tests passed | 858 |
| Failed tests | 0 |
| Regression duration | 6.56 seconds |
| Python files passing format verification | 96 |

Ruff linting, Python compilation and dependency consistency
checks passed.

Results were obtained in the local development environment.

Remote continuous integration is not yet configured.

## Development Roadmap

| Version | Milestone |
|---|---|
| v0.1.0 | Hatch the Duck - Core engine and basic UI |
| v0.2.0 | Duckling - API and database integration |
| v0.3.0 | Duck Pond - Containerized application |
| v0.4.0 | Duck Flock - Distributed processing |
| v0.5.0 | Duck Migration - Cloud deployment |
| v1.0.0 | Duck Lake - Production-ready portfolio release |

### Implementation Milestones

| Milestone | Capability | Status |
|---|---|---|
| DD-001 | Synthetic data generator | Implemented |
| DD-002 | CSV ingestion | Implemented |
| DD-003 | Dataset profiling | Implemented |
| DD-004 | Data cleansing | Implemented |
| DD-005 | Data validation | Implemented |
| DD-006 | Data deduplication | Implemented |
| DD-007 | Pipeline orchestration | Implemented |
| DD-008 | FastAPI service integration | Implemented |
| DD-009 | PostgreSQL integration | Planned |
| DD-010 | MinIO / S3 integration | Planned |
| DD-011 | RabbitMQ integration | Planned |
| DD-012 | React frontend integration | Planned |
| DD-013 | Docker containerization | Planned |
| DD-014 | CI/CD implementation | Planned |
| DD-015 | Kubernetes deployment | Planned |
| DD-016 | Observability integration | Planned |
| DD-017 | Infrastructure as Code | Planned |

## Development Status

Project initiated on November 27, 2026.

Local-first development with incremental cloud adoption.

Current implementation milestone: DD-008.

Next planned milestone: DD-009 - PostgreSQL Integration.

## Data Privacy

Development and testing use synthetic or appropriately licensed
public datasets. No confidential customer data is permitted.

Uploaded datasets and generated execution artifacts are excluded
from Git version control.

Raw audit details are disabled by default in API execution reports.

Processed datasets are not automatically anonymized.

---

Made for messy data. Built for reliability.
