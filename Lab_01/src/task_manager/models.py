"""Модель даних завдання."""

from dataclasses import dataclass
from enum import StrEnum


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

    @property
    def weight(self) -> int:
        """Порядок важливості: рядки сортувалися б за алфавітом."""
        return list(Priority).index(self)


class Status(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


@dataclass(slots=True)
class Task:
    id: int
    title: str
    description: str
    priority: Priority
    status: Status = Status.TODO

    @property
    def is_done(self) -> bool:
        return self.status is Status.DONE
