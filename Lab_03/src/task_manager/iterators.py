"""Власний iterator і нескінченні та рекурсивні генератори."""

from collections.abc import Iterable, Iterator
from itertools import count
from typing import Self

from task_manager.models import STATUSES

Nested = str | Iterable["Nested"]


class StatusPath:
    """Iterator за статусами від заданого до done: __iter__ і __next__ вручну."""

    def __init__(self, start: str = "todo") -> None:
        self._index = STATUSES.index(start)

    def __iter__(self) -> Self:
        return self

    def __next__(self) -> str:
        if self._index >= len(STATUSES):
            raise StopIteration
        status = STATUSES[self._index]
        self._index += 1
        return status


def task_codes(prefix: str = "TASK") -> Iterator[str]:
    """Нескінченний генератор; обмежувати його має споживач через islice."""
    for number in count(1):
        yield f"{prefix}-{number:04d}"


def flatten_subtasks(tasks: Nested) -> Iterator[str]:
    """Рекурсивний генератор: обходить вкладені підзавдання."""
    if isinstance(tasks, str):
        yield tasks
        return
    for task in tasks:
        yield from flatten_subtasks(task)
