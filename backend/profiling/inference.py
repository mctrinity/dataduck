"""Conservative data type inference for string-based datasets."""

import re
from datetime import date

import pandas as pd

from backend.profiling.models import InferredDataType
from backend.profiling.utils import missing_mask

INTEGER_PATTERN = re.compile(r"[+-]?(?:0|[1-9][0-9]*)")
DECIMAL_PATTERN = re.compile(r"[+-]?(?:0|[1-9][0-9]*)\.[0-9]+")
DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def classify_value(value: str) -> InferredDataType:
    """Classify a populated string without modifying it."""
    candidate = value.strip()

    if not candidate:
        return "empty"

    if candidate.lower() in {"true", "false"}:
        return "boolean"

    if INTEGER_PATTERN.fullmatch(candidate):
        return "integer"

    if DECIMAL_PATTERN.fullmatch(candidate):
        return "decimal"

    if DATE_PATTERN.fullmatch(candidate):
        try:
            date.fromisoformat(candidate)
        except ValueError:
            return "text"

        return "date"

    return "text"


def infer_data_type(series: pd.Series) -> InferredDataType:
    """Infer a column type from its populated string values."""
    values = series.astype("string")
    populated = values[~missing_mask(values)]

    if populated.empty:
        return "empty"

    detected_types = {classify_value(value) for value in populated.unique()}

    if detected_types == {"integer"}:
        return "integer"

    if detected_types <= {"integer", "decimal"}:
        return "decimal"

    if detected_types == {"boolean"}:
        return "boolean"

    if detected_types == {"date"}:
        return "date"

    if detected_types == {"text"}:
        return "text"

    return "mixed"
