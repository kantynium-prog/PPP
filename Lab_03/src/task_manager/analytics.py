"""Агрегація потоку за один прохід."""

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from itertools import accumulate, groupby, pairwise
from operator import attrgetter
from typing import Literal

from task_manager.models import TaskRecord


@dataclass
class TaskStatistics:
    completed: int = 0
    incomplete: int = 0
    priorities: Counter[str] = field(default_factory=Counter)

    @property
    def count(self) -> int:
        return self.completed + self.incomplete

    @property
    def completion_rate(self) -> float:
        return self.completed / self.count * 100 if self.count else 0.0


def calculate_statistics(tasks: Iterable[TaskRecord]) -> TaskStatistics:
    stats = TaskStatistics()
    for task in tasks:
        if task.status == "done":
            stats.completed += 1
        else:
            stats.incomplete += 1
        stats.priorities[task.priority] += 1
    return stats


def running_completion(tasks: Iterable[TaskRecord]) -> Iterator[float]:
    """Відсоток виконаних після кожного наступного запису."""
    totals = accumulate(int(task.status == "done") for task in tasks)
    for index, total in enumerate(totals, start=1):
        yield total / index * 100


def id_gaps(tasks: Iterable[TaskRecord]) -> Iterator[tuple[int, int]]:
    """Сусідні номери, між якими є пропуск: там були некоректні записи."""
    for previous, current in pairwise(task.task_id for task in tasks):
        if current - previous > 1:
            yield previous, current


def count_by(
    tasks: Iterable[TaskRecord], field_name: Literal["status", "priority"]
) -> Iterator[tuple[str, int]]:
    """groupby об'єднує лише сусідні елементи, тому записи спершу сортуються."""
    key = attrgetter(field_name)
    for value, group in groupby(sorted(tasks, key=key), key=key):
        yield value, sum(1 for _ in group)
