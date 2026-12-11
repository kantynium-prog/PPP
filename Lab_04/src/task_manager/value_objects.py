"""Незмінні об'єкти-значення та переліки."""

from dataclasses import dataclass
from enum import IntEnum, StrEnum
from functools import total_ordering

from task_manager.exceptions import InvalidValueError


class Priority(IntEnum):
    """Числові значення дають природне порівняння: HIGH > LOW."""

    LOW = 1
    MEDIUM = 2
    HIGH = 3

    @property
    def label(self) -> str:
        return self.name.lower()


class Status(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


@total_ordering
@dataclass(frozen=True, slots=True)
class Estimate:
    """Оцінка тривалості: підтримує додавання та порівняння."""

    hours: int

    def __post_init__(self) -> None:
        if self.hours < 0:
            raise InvalidValueError("Оцінка не може бути від'ємною")

    def __add__(self, other: "Estimate") -> "Estimate":
        return Estimate(self.hours + other.hours)

    def __lt__(self, other: "Estimate") -> bool:
        return self.hours < other.hours

    def __str__(self) -> str:
        return f"{self.hours} год"
