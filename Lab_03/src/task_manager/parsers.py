"""Очищення рядків і перетворення CSV на словники."""

import csv
from collections.abc import Iterable, Iterator


def clean_lines(lines: Iterable[str]) -> Iterator[str]:
    """Пропускає порожні рядки та коментарі."""
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            yield stripped


def parse_rows(lines: Iterable[str]) -> Iterator[dict[str, str]]:
    yield from csv.DictReader(lines)
