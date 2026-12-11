"""Бізнес-логіка дошки: статуси, фільтри, пошук, звіт."""

import logging
from dataclasses import replace
from pathlib import Path
from typing import Protocol

from task_manager.exceptions import NotificationError, StatusTransitionError
from task_manager.exporters import Exporter
from task_manager.models import Task
from task_manager.repository import TaskRepository

logger = logging.getLogger(__name__)

TRANSITIONS: dict[str, frozenset[str]] = {
    "todo": frozenset({"in_progress"}),
    "in_progress": frozenset({"todo", "done"}),
    "done": frozenset({"in_progress"}),
}


class Notifier(Protocol):
    def notify(self, message: str) -> None: ...


class ConsoleNotifier:
    def notify(self, message: str) -> None:
        print(f"[сповіщення] {message}")


def classify_progress(percent: float) -> str:
    """Стан роботи; використовується в експерименті з branch coverage."""
    if percent >= 100:
        return "завершено"
    if percent >= 50:
        return "більшість готова"
    return "початок роботи"


class TaskBoard:
    def __init__(
        self, repository: TaskRepository, notifier: Notifier, exporter: Exporter
    ) -> None:
        self._repository = repository
        self._notifier = notifier
        self._exporter = exporter

    def add(self, task: Task) -> None:
        self._repository.add(task)
        self._notify(f"Створено «{task.title}»")

    def change_status(self, task_id: int, status: str) -> Task:
        task = self._repository.get(task_id)
        if status not in TRANSITIONS.get(task.status, frozenset()):
            raise StatusTransitionError(
                f"Завдання № {task_id}: перехід {task.status} → {status} заборонено"
            )
        updated = replace(task, status=status)
        self._repository.update(updated)
        self._notify(f"«{task.title}»: {task.status} → {status}")
        return updated

    def filter(
        self, *, status: str | None = None, priority: str | None = None
    ) -> list[Task]:
        return [
            task
            for task in self._repository.all()
            if (status is None or task.status == status)
            and (priority is None or task.priority == priority)
        ]

    def find(self, text: str) -> list[Task]:
        query = text.strip().casefold()
        return [
            task
            for task in self._repository.all()
            if query in f"{task.title}\n{task.description}".casefold()
        ]

    def count_completed(self) -> tuple[int, int]:
        """Кількість виконаних і невиконаних завдань."""
        done = len(self.filter(status="done"))
        return done, len(self._repository.all()) - done

    def completion_percent(self) -> float:
        done, left = self.count_completed()
        return done / (done + left) * 100 if done + left else 0.0

    def export(self, path: Path, *, status: str) -> int:
        """Порожній результат не експортується, щоб не затерти старий звіт."""
        tasks = self.filter(status=status)
        return self._exporter.export(tasks, path) if tasks else 0

    def _notify(self, message: str) -> None:
        """Збій сповіщення не повинен скасовувати вже збережену зміну."""
        try:
            self._notifier.notify(message)
        except NotificationError:
            logger.warning("Сповіщення не надіслано: %s", message)
