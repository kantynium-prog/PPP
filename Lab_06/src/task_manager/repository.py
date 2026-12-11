"""Сховище завдань: контракт і реалізація в пам'яті."""

from collections.abc import Iterable
from typing import Protocol

from task_manager.exceptions import DuplicateTaskError, TaskNotFoundError
from task_manager.models import Task


class TaskRepository(Protocol):
    def add(self, task: Task) -> None: ...

    def get(self, task_id: int) -> Task: ...

    def update(self, task: Task) -> None: ...

    def all(self) -> list[Task]: ...


class InMemoryTaskRepository:
    """Використовується і застосунком, і тестами як fake."""

    def __init__(self, tasks: Iterable[Task] = ()) -> None:
        self._tasks: dict[int, Task] = {}
        for task in tasks:
            self.add(task)

    def add(self, task: Task) -> None:
        if task.task_id in self._tasks:
            raise DuplicateTaskError(f"Завдання № {task.task_id} вже існує")
        self._tasks[task.task_id] = task

    def get(self, task_id: int) -> Task:
        try:
            return self._tasks[task_id]
        except KeyError as error:
            raise TaskNotFoundError(f"Завдання № {task_id} не знайдено") from error

    def update(self, task: Task) -> None:
        self.get(task.task_id)
        self._tasks[task.task_id] = task

    def all(self) -> list[Task]:
        return list(self._tasks.values())
