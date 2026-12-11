"""Baseline: послідовні реалізації на чистому Python."""

import math
import random
from bisect import bisect_right
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date

from task_manager.models import Task

PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
HOURS_PER_DAY = 4

# Монте-Карло: у скільки разів реальна тривалість відрізняється від оцінки.
# Фіксований seed дає однакові сценарії в усіх процесах.
SCENARIOS = 2_000
_rng = random.Random(42)
FACTORS = tuple(_rng.lognormvariate(0, 0.4) for _ in range(SCENARIOS))

# оцінка в годинах і години, доступні до терміну
Workload = tuple[int, int]


@dataclass(frozen=True, slots=True)
class HourStatistics:
    count: int
    average: float
    minimum: int
    maximum: int
    std: float


def filter_tasks(
    tasks: Iterable[Task], *, status: str | None = None, priority: str | None = None
) -> list[Task]:
    return [
        task
        for task in tasks
        if (status is None or task.status == status)
        and (priority is None or task.priority == priority)
    ]


def sort_tasks(tasks: Iterable[Task]) -> list[Task]:
    """Спочатку найважливіші, серед них — найближчі за терміном."""
    return sorted(tasks, key=lambda t: (PRIORITY_ORDER[t.priority], t.deadline))


def count_by_status(tasks: Iterable[Task]) -> dict[str, int]:
    counts = Counter(task.status for task in tasks)
    return {status: counts[status] for status in ("todo", "in_progress", "done")}


def find_overdue(tasks: Iterable[Task], today: date) -> list[Task]:
    return [t for t in tasks if t.status != "done" and t.deadline < today]


def assignee_statistics(tasks: Iterable[Task]) -> dict[str, tuple[int, int, int]]:
    """Виконавець → (усього завдань, виконано, годин у невиконаних)."""
    groups: defaultdict[str, list[Task]] = defaultdict(list)
    for task in tasks:
        groups[task.assignee].append(task)
    return {
        name: (
            len(items),
            sum(1 for task in items if task.status == "done"),
            sum(task.hours for task in items if task.status != "done"),
        )
        for name, items in groups.items()
    }


def hour_statistics(hours: Sequence[int]) -> HourStatistics:
    if not hours:
        raise ValueError("Завдань немає")
    count = len(hours)
    average = sum(hours) / count
    variance = sum((value - average) ** 2 for value in hours) / count
    return HourStatistics(count, average, min(hours), max(hours), math.sqrt(variance))


def open_workloads(tasks: Iterable[Task], today: date) -> list[Workload]:
    """Вхідні дані для оцінки ризику: лише невиконані завдання."""
    return [
        (task.hours, max(0, (task.deadline - today).days) * HOURS_PER_DAY)
        for task in tasks
        if task.status != "done"
    ]


def delay_risk(workload: Workload) -> float:
    """CPU-bound операція: частка сценаріїв, у яких завдання запізниться."""
    hours, available = workload
    late = 0
    for factor in FACTORS:
        if hours * factor > available:
            late += 1
    return late / SCENARIOS


def risks_sequential(workloads: Sequence[Workload]) -> list[float]:
    return [delay_risk(workload) for workload in workloads]


def risks_bisect(workloads: Sequence[Workload]) -> list[float]:
    """Кращий алгоритм на чистому Python: двійковий пошук у сортованих сценаріях."""
    factors = sorted(FACTORS)
    return [
        (SCENARIOS - bisect_right(factors, available / hours)) / SCENARIOS
        for hours, available in workloads
    ]
