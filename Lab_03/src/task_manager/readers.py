"""Джерела даних: потокове та повне читання."""

import csv
from collections.abc import Iterator
from pathlib import Path


def read_lines(path: Path) -> Iterator[str]:
    """Віддає рядки по одному; файл закривається разом із генератором."""
    with path.open("r", encoding="utf-8", newline="") as file:
        yield from file


def read_all_rows(path: Path) -> list[dict[str, str]]:
    """Eager-варіант: увесь файл одразу опиняється в пам'яті."""
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))
