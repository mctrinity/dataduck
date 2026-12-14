"""Configuration for the DataDuck API service."""

from pathlib import Path

APP_NAME = "DataDuck"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = (
    "DataDuck is a data quality platform for profiling, "
    "cleansing, validation, deduplication, and configurable "
    "data pipeline orchestration."
)

API_PREFIX = "/api/v1"

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASETS_DIRECTORY = PROJECT_ROOT / "datasets"
UPLOADS_DIRECTORY = DATASETS_DIRECTORY / "uploads"
PROCESSED_DIRECTORY = DATASETS_DIRECTORY / "processed"

PIPELINES_DIRECTORY = PROJECT_ROOT / "configs" / "pipelines"

MAX_UPLOAD_SIZE_BYTES = 10 * 1024 * 1024
UPLOAD_CHUNK_SIZE_BYTES = 1024 * 1024

# API-managed pipeline executions
EXECUTIONS_DIRECTORY = PROCESSED_DIRECTORY / "api"

APPROVED_PIPELINES = {
    "customer_pipeline": PIPELINES_DIRECTORY / "customer_pipeline.json",
}

# HTTP request body protection
MAX_REQUEST_SIZE_BYTES = MAX_UPLOAD_SIZE_BYTES + (1024 * 1024)
