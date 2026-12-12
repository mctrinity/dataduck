"""Automated tests for core cleansing transformations."""

import re

import pytest

from backend.cleansing import transformations as t


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("  London  ", "London"),
        ("London", "London"),
        ("   ", ""),
        ("", ""),
        ("\tLondon\n", "London"),
        ("\u00a0London\u00a0", "London"),
        ("  001234  ", "001234"),
        ("  London Road  ", "London Road"),
    ],
)
def test_trim_whitespace(original, expected):
    assert t.trim_whitespace(original) == expected


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("London   Road", "London Road"),
        ("London\t\nRoad", "London Road"),
        ("  London  ", " London "),
        ("London Road", "London Road"),
        ("", ""),
        ("   ", " "),
        ("London\u00a0\u00a0Road", "London Road"),
        ("001234", "001234"),
    ],
)
def test_collapse_whitespace(original, expected):
    assert t.collapse_whitespace(original) == expected


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("london", "LONDON"),
        ("sw1a 1aa", "SW1A 1AA"),
        ("LONDON", "LONDON"),
        ("", ""),
        ("001234", "001234"),
        ("caf\u00e9", "CAF\u00c9"),
        ("stra\u00dfe", "STRASSE"),
    ],
)
def test_uppercase(original, expected):
    assert t.uppercase(original) == expected


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("LONDON", "london"),
        ("London", "london"),
        ("london", "london"),
        ("", ""),
        ("001234", "001234"),
        ("CAF\u00c9", "caf\u00e9"),
    ],
)
def test_lowercase(original, expected):
    assert t.lowercase(original) == expected


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("mICHAEL sMITH", "Michael Smith"),
        ("MICHAEL", "Michael"),
        ("Michael", "Michael"),
        ("", ""),
        ("001234", "001234"),
        ("anne-marie", "Anne-Marie"),
        ("o'connor", "O'Connor"),
        ("McDonald", "Mcdonald"),
        ("  london  ", "  London  "),
        ("caf\u00e9", "Caf\u00e9"),
    ],
)
def test_title_case(original, expected):
    assert t.title_case(original) == expected


@pytest.mark.parametrize(
    ("original", "characters", "expected"),
    [
        ("AB-123#456", "-#", "AB123456"),
        ("A-B-C", "-", "ABC"),
        ("ABC", "#", "ABC"),
        ("ABC", "ABC", ""),
        ("", "-", ""),
        ("ABC", "", "ABC"),
        ("  London  ", " ", "London"),
        ("001-234", "-", "001234"),
        ("caf\u00e9", "\u00e9", "caf"),
        ("aabbcc", "ab", "cc"),
    ],
)
def test_remove_characters(original, characters, expected):
    assert t.remove_characters(original, characters) == expected


@pytest.mark.parametrize(
    ("original", "old", "new", "expected"),
    [
        ("Example Limited", "Limited", "Ltd", "Example Ltd"),
        ("LIMITED", "Limited", "Ltd", "LIMITED"),
        ("ABC-123", "-", "", "ABC123"),
        ("aaa", "a", "b", "bbb"),
        ("London", "Paris", "Rome", "London"),
        ("", "x", "y", ""),
        ("a.b.c", ".", "-", "a-b-c"),
        ("001234", "123", "456", "004564"),
        ("aaaa", "aa", "b", "bb"),
        ("caf\u00e9", "\u00e9", "e", "cafe"),
    ],
)
def test_replace_text(original, old, new, expected):
    assert t.replace_text(original, old, new) == expected


@pytest.mark.parametrize(
    ("original", "pattern", "replacement", "expected"),
    [
        ("AB-123-456", r"[^A-Za-z0-9]", "", "AB123456"),
        ("AB-00123", r"[^0-9]", "", "00123"),
        ("London   Road", r"\s+", " ", "London Road"),
        ("ABC123", r"\d+", "X", "ABCX"),
        ("ABC", r"\d+", "", "ABC"),
        ("", r"\d+", "", ""),
        (
            "Smith, Michael",
            r"(\w+), (\w+)",
            r"\2 \1",
            "Michael Smith",
        ),
        ("London", r"(?i)london", "LONDON", "LONDON"),
        ("123-456", r"-", "", "123456"),
        ("a.b.c", r"\.", "-", "a-b-c"),
    ],
)
def test_regex_replace(original, pattern, replacement, expected):
    assert t.regex_replace(original, pattern, replacement) == expected


@pytest.mark.parametrize(
    "pattern",
    ["[", "(", "*"],
)
def test_invalid_regex_pattern(pattern):
    with pytest.raises(re.error):
        t.regex_replace("ABC", pattern, "")


def test_invalid_regex_capture_group():
    with pytest.raises(re.error):
        t.regex_replace("ABC", "(A)", r"\2")


@pytest.mark.parametrize(
    ("original", "expected"),
    [
        ("Michael@EXAMPLE.COM", "Michael@example.com"),
        ("MICHAEL@EXAMPLE.COM", "MICHAEL@example.com"),
        ("Michael@example.com", "Michael@example.com"),
        ("Michael+Tag@EXAMPLE.COM", "Michael+Tag@example.com"),
        ("Michael@SUB.EXAMPLE.COM", "Michael@sub.example.com"),
        ("Michael.EXAMPLE.COM", "Michael.EXAMPLE.COM"),
        ("Michael@@EXAMPLE.COM", "Michael@@EXAMPLE.COM"),
        ("@EXAMPLE.COM", "@EXAMPLE.COM"),
        ("Michael@", "Michael@"),
        ("Michael @EXAMPLE.COM", "Michael @EXAMPLE.COM"),
        (" Michael@EXAMPLE.COM", " Michael@EXAMPLE.COM"),
        ("Michael@EXAMPLE.COM ", "Michael@EXAMPLE.COM "),
        ("Michael@EXAMPLE\t.COM", "Michael@EXAMPLE\t.COM"),
        ("", ""),
        ("NULL", "NULL"),
    ],
)
def test_normalize_email_domain(original, expected):
    assert t.normalize_email_domain(original) == expected


@pytest.mark.parametrize(
    ("original", "form", "expected"),
    [
        ("Cafe\u0301", "NFC", "Caf\u00e9"),
        ("Caf\u00e9", "NFD", "Cafe\u0301"),
        ("Caf\u00e9", "NFC", "Caf\u00e9"),
        ("\uff21\uff22\uff23", "NFKC", "ABC"),
        ("\uff10\uff10\uff11", "NFKC", "001"),
        ("\ufb01", "NFKD", "fi"),
        ("\ufb01", "NFC", "\ufb01"),
        ("", "NFC", ""),
        ("001234", "NFKC", "001234"),
    ],
)
def test_normalize_unicode(original, form, expected):
    assert t.normalize_unicode(original, form) == expected


@pytest.mark.parametrize("form", ["INVALID", "nfc", ""])
def test_invalid_unicode_form(form):
    with pytest.raises(ValueError):
        t.normalize_unicode("London", form)


@pytest.mark.parametrize(
    ("function", "original"),
    [
        (t.trim_whitespace, "  London  "),
        (t.collapse_whitespace, "London   Road"),
        (t.uppercase, "london"),
        (t.lowercase, "LONDON"),
        (t.title_case, "mICHAEL"),
        (t.normalize_email_domain, "Michael@EXAMPLE.COM"),
    ],
)
def test_idempotent_transformations(function, original):
    first = function(original)
    second = function(first)

    assert first == second


def test_sequential_transformations():
    original = "  mICHAEL   sMITH  "

    result = t.trim_whitespace(original)
    result = t.collapse_whitespace(result)
    result = t.title_case(result)

    assert result == "Michael Smith"
    assert original == "  mICHAEL   sMITH  "


def test_transformation_order_matters():
    original = "London"

    first = t.lowercase(t.uppercase(original))
    second = t.uppercase(t.lowercase(original))

    assert first == "london"
    assert second == "LONDON"
    assert first != second


def test_replacement_is_not_always_idempotent():
    original = "a"

    first = t.replace_text(original, "a", "aa")
    second = t.replace_text(first, "a", "aa")

    assert first == "aa"
    assert second == "aaaa"
