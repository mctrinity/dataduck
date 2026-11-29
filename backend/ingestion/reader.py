"""Read and validate CSV datasets without modifying source data."""

import csv
import hashlib
import io
from pathlib import Path

import pandas as pd

from backend.ingestion.exceptions import (
    DatasetEmptyError,
    DatasetEncodingError,
    DatasetFileError,
    DatasetFormatError,
    DatasetHeaderError,
)
from backend.ingestion.models import DatasetMetadata, IngestionResult


def read_csv(
    file_path: str | Path,
    encoding: str = "utf-8-sig",
    delimiter: str = ",",
) -> IngestionResult:
    """Read a CSV dataset while preserving original field values."""
    path = Path(file_path)

    if (
        not isinstance(delimiter, str)
        or len(delimiter) != 1
        or delimiter in ("\r", "\n", "\x00", '"')
    ):
        raise DatasetFormatError("Invalid CSV delimiter.")

    if not isinstance(encoding, str) or not encoding.strip():
        raise DatasetEncodingError("Invalid dataset encoding.")

    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise DatasetFileError(f"Cannot read dataset: {path.name}") from exc

    if not raw:
        raise DatasetEmptyError("Dataset file is empty.")

    try:
        content = raw.decode(encoding)
    except (UnicodeError, LookupError) as exc:
        raise DatasetEncodingError(f"Cannot decode dataset using {encoding}.") from exc

    if "\x00" in content:
        raise DatasetFormatError("Dataset contains null characters.")

    stream = io.StringIO(content, newline="")
    reader = csv.reader(
        stream,
        delimiter=delimiter,
        strict=True,
    )

    try:
        headers = next(reader, None)

        if not headers:
            raise DatasetEmptyError("Dataset has no header.")

        if any(not header.strip() for header in headers):
            raise DatasetHeaderError("Dataset contains blank column names.")

        if len(set(headers)) != len(headers):
            raise DatasetHeaderError("Dataset contains duplicate column names.")

        rows = []

        for row in reader:
            if len(row) != len(headers):
                raise DatasetFormatError(
                    f"Malformed record ending at line {reader.line_num}: "
                    f"expected {len(headers)} fields, "
                    f"found {len(row)}."
                )

            rows.append(row)

    except csv.Error as exc:
        raise DatasetFormatError(
            f"CSV parsing failed near line {reader.line_num}: {exc}"
        ) from exc

    if not rows:
        raise DatasetEmptyError("Dataset contains no data records.")

    dataframe = pd.DataFrame(
        rows,
        columns=headers,
        dtype=str,
    )

    metadata = DatasetMetadata(
        filename=path.name,
        file_size_bytes=len(raw),
        encoding=encoding,
        delimiter=delimiter,
        row_count=len(dataframe),
        column_count=len(headers),
        columns=tuple(headers),
        sha256=hashlib.sha256(raw).hexdigest(),
    )

    return IngestionResult(
        dataframe=dataframe,
        metadata=metadata,
    )
