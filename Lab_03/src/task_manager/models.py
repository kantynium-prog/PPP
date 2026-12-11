"""Незмінний запис, який рухається конвеєром."""

from dataclasses import dataclass
from typing import NamedTuple

PRIORITIES = ("low", "medium", "high")
STATUSES = ("todo", "in_progress", "done")


class TaskRecord(NamedTuple):
    task_id: int
    title: str
    description: str
    priority: str
    status: str


@dataclass
class StreamStats:
    """Лічильники, які заповнює стадія валідації."""

    valid: int = 0
    invalid: int = 0
