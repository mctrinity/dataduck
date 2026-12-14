"""Survivor selection strategies for duplicate records."""


def keep_first(row_positions: tuple[int, ...]) -> int:
    """Retain the first occurrence in a duplicate group."""

    if not row_positions:
        raise ValueError("Row positions must not be empty.")

    return min(row_positions)


def keep_last(row_positions: tuple[int, ...]) -> int:
    """Retain the last occurrence in a duplicate group."""

    if not row_positions:
        raise ValueError("Row positions must not be empty.")

    return max(row_positions)
