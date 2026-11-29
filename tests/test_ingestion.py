"""Automated tests for CSV dataset ingestion."""

import hashlib
from dataclasses import FrozenInstanceError

import pytest

from backend.ingestion.exceptions import (
    DatasetEmptyError,
    DatasetEncodingError,
    DatasetFileError,
    DatasetFormatError,
    DatasetHeaderError,
)
from backend.ingestion.reader import read_csv


def create_csv(tmp_path, content, encoding="utf-8"):
    """Create a temporary CSV dataset."""
    path = tmp_path / "dataset.csv"
    path.write_bytes(content.encode(encoding))
    return path


class TestSuccessfulIngestion:
    """Validate successful CSV ingestion."""

    def test_basic_ingestion(self, tmp_path):
        path = create_csv(tmp_path, "id,name\n001,Alice\n002,Bob\n")
        result = read_csv(path)

        assert result.metadata.row_count == 2
        assert result.metadata.column_count == 2
        assert result.dataframe.values.tolist() == [
            ["001", "Alice"],
            ["002", "Bob"],
        ]

    def test_single_column(self, tmp_path):
        path = create_csv(tmp_path, "name\nAlice\nBob\n")
        result = read_csv(path)

        assert result.metadata.column_count == 1
        assert result.metadata.row_count == 2

    def test_single_record(self, tmp_path):
        path = create_csv(tmp_path, "id,name\n001,Alice\n")
        assert read_csv(path).metadata.row_count == 1

    def test_no_trailing_newline(self, tmp_path):
        path = create_csv(tmp_path, "id,name\n001,Alice")
        assert read_csv(path).metadata.row_count == 1

    def test_duplicate_records_preserved(self, tmp_path):
        path = create_csv(tmp_path, "id,name\n001,Alice\n001,Alice\n")
        result = read_csv(path)

        assert result.metadata.row_count == 2
        assert result.dataframe.duplicated().sum() == 1


class TestValuePreservation:
    """Ensure ingestion does not cleanse or transform data."""

    @pytest.mark.parametrize(
        "value",
        [
            "001234",
            "07700900001",
            "NA",
            "NULL",
            "NaN",
            "None",
            "01/02/2026",
            "1.00",
            "1e10",
            "TRUE",
            "False",
            "  London  ",
            "",
            "INVALID",
            "bugger",
        ],
    )
    def test_original_values(self, tmp_path, value):
        path = create_csv(tmp_path, f'id,value\n001,"{value}"\n')
        result = read_csv(path)

        actual = result.dataframe.iloc[0, 1]

        assert actual == value
        assert isinstance(actual, str)

    def test_empty_fields(self, tmp_path):
        path = create_csv(tmp_path, "id,name,email\n001,,\n")
        result = read_csv(path)

        assert result.dataframe.values.tolist() == [["001", "", ""]]
        assert not result.dataframe.isna().any().any()

    def test_all_fields_empty(self, tmp_path):
        path = create_csv(tmp_path, "id,name,email\n,,\n")
        result = read_csv(path)

        assert result.dataframe.values.tolist() == [["", "", ""]]

    def test_header_whitespace_preserved(self, tmp_path):
        path = create_csv(tmp_path, " id , Name \n001,Alice\n")
        result = read_csv(path)

        assert result.metadata.columns == (" id ", " Name ")


class TestEncoding:
    """Validate supported encodings and decoding failures."""

    @pytest.mark.parametrize(
        "encoding",
        ["utf-8", "utf-8-sig", "cp1252", "latin-1", "utf-16"],
    )
    def test_supported_encodings(self, tmp_path, encoding):
        path = create_csv(
            tmp_path,
            "id,name\n001,Jos\u00e9\n",
            encoding=encoding,
        )
        result = read_csv(path, encoding=encoding)

        assert result.dataframe.iloc[0, 1] == "Jos\u00e9"
        assert result.metadata.encoding == encoding

    def test_default_bom_handling(self, tmp_path):
        path = create_csv(
            tmp_path,
            "id,name\n001,Alice\n",
            encoding="utf-8-sig",
        )

        assert read_csv(path).metadata.columns == ("id", "name")

    def test_invalid_utf8(self, tmp_path):
        path = tmp_path / "invalid.csv"
        path.write_bytes(b"id,name\n001,\xff\n")

        with pytest.raises(DatasetEncodingError):
            read_csv(path)

    @pytest.mark.parametrize(
        "encoding",
        ["unknown-encoding", "", " ", None, 123],
    )
    def test_invalid_encoding(self, tmp_path, encoding):
        path = create_csv(tmp_path, "id,name\n001,Alice\n")

        with pytest.raises(DatasetEncodingError):
            read_csv(path, encoding=encoding)


class TestDelimiters:
    """Validate configurable CSV delimiters."""

    @pytest.mark.parametrize("delimiter", [",", ";", "\t", "|"])
    def test_supported_delimiters(self, tmp_path, delimiter):
        content = f"id{delimiter}name\n001{delimiter}Alice\n"
        path = create_csv(tmp_path, content)
        result = read_csv(path, delimiter=delimiter)

        assert result.metadata.delimiter == delimiter
        assert result.metadata.column_count == 2
        assert result.dataframe.values.tolist() == [["001", "Alice"]]

    @pytest.mark.parametrize(
        "delimiter",
        ["", "::", "\n", "\r", "\x00", '"', None, 123],
    )
    def test_invalid_delimiters(self, tmp_path, delimiter):
        path = create_csv(tmp_path, "id,name\n001,Alice\n")

        with pytest.raises(DatasetFormatError):
            read_csv(path, delimiter=delimiter)


class TestQuotedFields:
    """Validate CSV quoting and multiline records."""

    def test_quoted_delimiter(self, tmp_path):
        path = create_csv(tmp_path, 'id,address\n001,"London, UK"\n')

        assert read_csv(path).dataframe.iloc[0, 1] == "London, UK"

    def test_escaped_quotes(self, tmp_path):
        path = create_csv(tmp_path, 'id,note\n001,"He said ""Hello"""\n')

        assert read_csv(path).dataframe.iloc[0, 1] == 'He said "Hello"'

    def test_multiline_field(self, tmp_path):
        path = create_csv(tmp_path, 'id,note\n001,"Line 1\nLine 2"\n')

        assert read_csv(path).dataframe.iloc[0, 1] == "Line 1\nLine 2"

    @pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
    def test_line_endings(self, tmp_path, newline):
        content = newline.join(["id,name", "001,Alice", "002,Bob"])
        path = create_csv(tmp_path, content)

        assert read_csv(path).metadata.row_count == 2


class TestInvalidDatasets:
    """Validate rejection of invalid datasets."""

    @pytest.mark.parametrize("content", ["", "\n", "id,name\n"])
    def test_empty_dataset(self, tmp_path, content):
        path = create_csv(tmp_path, content)

        with pytest.raises(DatasetEmptyError):
            read_csv(path)

    @pytest.mark.parametrize(
        "content",
        [
            "id,id\n001,Alice\n",
            "id,\n001,Alice\n",
            ",name\n001,Alice\n",
            "id,   \n001,Alice\n",
        ],
    )
    def test_invalid_headers(self, tmp_path, content):
        path = create_csv(tmp_path, content)

        with pytest.raises(DatasetHeaderError):
            read_csv(path)

    @pytest.mark.parametrize(
        "content",
        [
            "id,name\n001\n",
            "id,name\n001,Alice,Extra\n",
            "id,name\n001,Alice\n\n002,Bob\n",
            'id,name\n001,"Alice\n',
            'id,name\n001,"Alice"x\n',
            "id,name\n001,Ali\x00ce\n",
        ],
    )
    def test_malformed_records(self, tmp_path, content):
        path = create_csv(tmp_path, content)

        with pytest.raises(DatasetFormatError):
            read_csv(path)

    def test_missing_file(self, tmp_path):
        with pytest.raises(DatasetFileError):
            read_csv(tmp_path / "missing.csv")

    def test_directory_instead_of_file(self, tmp_path):
        with pytest.raises(DatasetFileError):
            read_csv(tmp_path)


class TestMetadata:
    """Validate metadata and source file integrity."""

    def test_metadata_values(self, tmp_path):
        path = create_csv(tmp_path, "id,name\n001,Alice\n")
        metadata = read_csv(path).metadata

        assert metadata.filename == "dataset.csv"
        assert metadata.file_size_bytes == path.stat().st_size
        assert metadata.encoding == "utf-8-sig"
        assert metadata.delimiter == ","
        assert metadata.row_count == 1
        assert metadata.column_count == 2
        assert metadata.columns == ("id", "name")

    def test_sha256_fingerprint(self, tmp_path):
        path = create_csv(tmp_path, "id,name\n001,Alice\n")
        expected = hashlib.sha256(path.read_bytes()).hexdigest()

        assert read_csv(path).metadata.sha256 == expected

    def test_metadata_immutable(self, tmp_path):
        path = create_csv(tmp_path, "id,name\n001,Alice\n")
        metadata = read_csv(path).metadata

        with pytest.raises(FrozenInstanceError):
            metadata.row_count = 999

    def test_source_file_unchanged(self, tmp_path):
        path = create_csv(tmp_path, "id,name\n001,Alice\n")
        original = path.read_bytes()
        original_mtime = path.stat().st_mtime_ns

        read_csv(path)

        assert path.read_bytes() == original
        assert path.stat().st_mtime_ns == original_mtime

    def test_string_path_supported(self, tmp_path):
        path = create_csv(tmp_path, "id,name\n001,Alice\n")

        assert read_csv(str(path)).metadata.row_count == 1
