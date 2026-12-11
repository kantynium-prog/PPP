"""Стадії валідації, фільтрації та пошуку."""

from collections.abc import Callable, Iterable, Iterator
from typing import TypeVar

from task_manager.models import PRIORITIES, STATUSES, StreamStats, TaskRecord

T = TypeVar("T")


def validate_tasks(
    rows: Iterable[dict[str, str]], stats: StreamStats | None = None
) -> Iterator[TaskRecord]:
    """Перетворює рядки на записи, пропускаючи й рахуючи некоректні."""
    stats = stats if stats is not None else StreamStats()
    for row in rows:
        try:
            task = TaskRecord(
                task_id=int(row["task_id"]),
                title=row["title"].strip(),
                description=row["description"].strip(),
                priority=row["priority"].strip().lower(),
                status=row["status"].strip().lower(),
            )
        except (KeyError, TypeError, ValueError, AttributeError):
            stats.invalid += 1
            continue
        if (
            task.task_id <= 0
            or not task.title
            or task.priority not in PRIORITIES
            or task.status not in STATUSES
        ):
            stats.invalid += 1
            continue
        stats.valid += 1
        yield task


def filter_tasks(
    tasks: Iterable[TaskRecord],
    *,
    status: str | None = None,
    priority: str | None = None,
) -> Iterator[TaskRecord]:
    for task in tasks:
        if status is not None and task.status != status:
            continue
        if priority is not None and task.priority != priority:
            continue
        yield task


def find_first(items: Iterable[T], predicate: Callable[[T], bool]) -> T | None:
    """Зупиняє весь конвеєр, щойно знайдено перший збіг."""
    return next((item for item in items if predicate(item)), None)


def find_by_id(tasks: Iterable[TaskRecord], task_id: int) -> TaskRecord | None:
    return find_first(tasks, lambda task: task.task_id == task_id)


def search_by_title(tasks: Iterable[TaskRecord], text: str) -> Iterator[TaskRecord]:
    query = text.casefold()
    return (task for task in tasks if query in task.title.casefold())
