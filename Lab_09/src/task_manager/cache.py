"""Кеш статистики dashboard з інвалідацією за версією сховища."""

from dataclasses import dataclass
from datetime import date
from functools import lru_cache

from task_manager.analytics import assignee_statistics, count_by_status, find_overdue
from task_manager.models import TaskStore


@dataclass(frozen=True, slots=True)
class Dashboard:
    todo: int
    in_progress: int
    done: int
    overdue: int
    busiest: str


class DashboardCache:
    """Версія входить у ключ, тому після зміни завдань буде cache miss.

    Дата теж є частиною ключа: прострочені завдання залежать від неї.
    """

    def __init__(self, store: TaskStore, maxsize: int = 16) -> None:
        self._store = store
        # кеш належить екземпляру, щоб не утримувати завдання глобально
        self._cached = lru_cache(maxsize=maxsize)(self._calculate)

    def _calculate(self, today: date, version: int) -> Dashboard:
        tasks = self._store.tasks
        people = assignee_statistics(tasks)
        return Dashboard(
            **count_by_status(tasks),
            overdue=len(find_overdue(tasks, today)),
            busiest=max(people, key=lambda name: people[name][2], default="—"),
        )

    def get(self, today: date) -> Dashboard:
        return self._cached(today, self._store.version)

    def info(self) -> str:
        info = self._cached.cache_info()
        return f"hits={info.hits}, misses={info.misses}, currsize={info.currsize}"

    def clear(self) -> None:
        self._cached.cache_clear()
