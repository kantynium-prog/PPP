"""Вузькі інтерфейси, від яких залежать сервіси."""

from collections.abc import Iterable, Sequence
from typing import Protocol, runtime_checkable

from task_manager.models import Task
from task_manager.value_objects import Status


class HasId(Protocol):
    @property
    def id(self) -> int: ...


class TaskSource(Protocol):
    """Сервісу звітів достатньо вміти лише читати завдання."""

    def all(self) -> list[Task]: ...


class TaskStorage(TaskSource, Protocol):
    """Сервісу завдань потрібно ще й додавати та знаходити їх."""

    def add(self, item: Task) -> None: ...

    def get(self, item_id: int) -> Task: ...


class TaskPolicy(Protocol):
    """Правило зміни статусу; порушення — PolicyViolationError."""

    def check(self, task: Task, status: Status, tasks: Sequence[Task]) -> None: ...


@runtime_checkable
class Exporter(Protocol):
    def export(self, tasks: Iterable[Task]) -> str: ...


@runtime_checkable
class Notifier(Protocol):
    def notify(self, message: str) -> None: ...
