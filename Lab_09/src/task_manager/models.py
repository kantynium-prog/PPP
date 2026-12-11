"""Завдання та їх сховище з номером версії для інвалідації кешу."""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date


@dataclass(frozen=True, slots=True)
class Task:
    task_id: int
    title: str
    priority: str
    status: str
    assignee: str
    hours: int
    deadline: date


class TaskStore:
    def __init__(self, tasks: Iterable[Task] = ()) -> None:
        self._tasks = {task.task_id: task for task in tasks}
        self.version = 0

    @property
    def tasks(self) -> list[Task]:
        return list(self._tasks.values())

    def add(self, task: Task) -> None:
        if task.task_id in self._tasks:
            raise ValueError(f"Завдання № {task.task_id} вже існує")
        self._tasks[task.task_id] = task
        self.version += 1  # попередні ключі кешу стають неактуальними

    def update(
        self,
        task_id: int,
        *,
        status: str | None = None,
        priority: str | None = None,
        assignee: str | None = None,
    ) -> Task:
        """Змінює статус, пріоритет або виконавця."""
        task = self._tasks[task_id]
        updated = replace(
            task,
            status=status or task.status,
            priority=priority or task.priority,
            assignee=assignee or task.assignee,
        )
        self._tasks[task_id] = updated
        self.version += 1
        return updated
