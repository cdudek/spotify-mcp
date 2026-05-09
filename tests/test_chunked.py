"""Unit tests for the chunked() helper used to batch playlist mutations."""

from __future__ import annotations

import pytest

from clients.spotify import chunked


@pytest.mark.parametrize(
    "items, size, expected",
    [
        ([], 100, []),
        ([1], 100, [[1]]),
        (list(range(100)), 100, [list(range(100))]),
        (list(range(101)), 100, [list(range(100)), [100]]),
        (list(range(250)), 100, [list(range(100)), list(range(100, 200)), list(range(200, 250))]),
        ([1, 2, 3, 4, 5], 2, [[1, 2], [3, 4], [5]]),
    ],
)
def test_chunked(items: list[int], size: int, expected: list[list[int]]) -> None:
    assert chunked(items, size) == expected
