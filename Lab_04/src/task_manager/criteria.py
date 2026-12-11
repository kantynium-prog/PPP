"""Стратегії відбору завдань (Strategy pattern)."""

from abc import ABC, abstractmethod

from task_manager.models import Task
from task_manager.value_objects import Priority, Status


class SearchCriterion(ABC):
    @abstractmethod
    def matches(self, task: Task) -> bool:
        """Чи відповідає завдання критерію."""

    def __and__(self, other: "SearchCriterion") -> "SearchCriterion":
        return AllOf(self, other)


class AllOf(SearchCriterion):
    """Композиція критеріїв через логічне «і»."""

    def __init__(self, *criteria: SearchCriterion) -> None:
        self._criteria = criteria

    def matches(self, task: Task) -> bool:
        return all(criterion.matches(task) for criterion in self._criteria)


class ByStatus(SearchCriterion):
    def __init__(self, status: Status) -> None:
        self._status = status

    def matches(self, task: Task) -> bool:
        return task.status is self._status


class ByPriority(SearchCriterion):
    """Завдання з пріоритетом, не нижчим за заданий."""

    def __init__(self, minimum: Priority) -> None:
        self._minimum = minimum

    def matches(self, task: Task) -> bool:
        return task.priority >= self._minimum


class ByText(SearchCriterion):
    def __init__(self, text: str) -> None:
        self._text = text.casefold()

    def matches(self, task: Task) -> bool:
        return self._text in f"{task.title}\n{task.description}".casefold()
