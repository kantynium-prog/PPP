"""Агрегація та підсумкова статистика."""

from collections import Counter
from collections.abc import Iterable
from typing import Any

from task_manager.data import TaskRecord
from task_manager.processors import get_unique_assignees, group_by_status


def average_hours(*tasks: TaskRecord) -> float:
    if not tasks:
        return 0.0
    return sum(task["hours"] for task in tasks) / len(tasks)


def find_longest(tasks: Iterable[TaskRecord]) -> TaskRecord | None:
    return max(tasks, key=lambda task: task["hours"], default=None)


def count_completed(tasks: list[TaskRecord]) -> tuple[int, int]:
    """Повертає незмінну пару (виконані, невиконані)."""
    done = sum(task["status"] == "done" for task in tasks)
    return done, len(tasks) - done


def count_priorities(tasks: Iterable[TaskRecord]) -> Counter[str]:
    return Counter(task["priority"] for task in tasks)


def hours_by_status(tasks: Iterable[TaskRecord]) -> dict[str, int]:
    return {
        status: sum(task["hours"] for task in items)
        for status, items in group_by_status(tasks).items()
    }


def build_summary(tasks: list[TaskRecord], **metadata: Any) -> dict[str, Any]:
    longest = find_longest(tasks)
    done, left = count_completed(tasks)
    return {
        "total": len(tasks),
        "done": done,
        "left": left,
        "assignees": len(get_unique_assignees(tasks)),
        "average_hours": round(average_hours(*tasks), 2),
        "longest": longest["title"] if longest else None,
        "priorities": dict(count_priorities(tasks)),
        **metadata,
    }
