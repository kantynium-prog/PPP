"""Пошук, фільтрація, сортування, групування та індексація завдань."""

from collections import defaultdict
from collections.abc import Callable, Iterable
from typing import Any

from task_manager.data import PRIORITIES, TaskRecord
from task_manager.decorators import log_operation

Predicate = Callable[[TaskRecord], bool]
Step = Callable[[list[TaskRecord]], list[TaskRecord]]


def get_unique_assignees(tasks: Iterable[TaskRecord]) -> set[str]:
    return {task["assignee"] for task in tasks}


def create_id_index(tasks: Iterable[TaskRecord]) -> dict[str, TaskRecord]:
    return {task["id"]: task for task in tasks}


def find_linear(tasks: Iterable[TaskRecord], task_id: str) -> TaskRecord | None:
    for task in tasks:
        if task["id"] == task_id:
            return task
    return None


@log_operation("пошук за назвою")
def find_by_title(tasks: Iterable[TaskRecord], text: str) -> list[TaskRecord]:
    query = text.casefold()
    return [task for task in tasks if query in task["title"].casefold()]


def create_priority_filter(minimum: str) -> Predicate:
    """Closure: повернута функція пам'ятає обчислене значення threshold."""
    threshold = PRIORITIES.index(minimum)

    def is_important(task: TaskRecord) -> bool:
        return PRIORITIES.index(task["priority"]) >= threshold

    return is_important


def create_hours_filter(minimum: int, maximum: int) -> Predicate:
    return lambda task: minimum <= task["hours"] <= maximum


@log_operation("фільтрація")
def filter_tasks(
    tasks: Iterable[TaskRecord], *predicates: Predicate, **equals: Any
) -> list[TaskRecord]:
    """Універсальний фільтр.

    *predicates — довільна кількість умов-функцій;
    **equals — точна рівність полів, наприклад status="todo".
    """
    return [
        task
        for task in tasks
        if all(predicate(task) for predicate in predicates)
        and all(dict(task).get(field) == value for field, value in equals.items())
    ]


@log_operation("сортування")
def sort_tasks(
    tasks: Iterable[TaskRecord], *fields: str, reverse: bool = False
) -> list[TaskRecord]:
    keys = fields or ("title",)
    return sorted(
        tasks,
        key=lambda task: tuple(dict(task)[field] for field in keys),
        reverse=reverse,
    )


@log_operation("групування")
def group_by_status(tasks: Iterable[TaskRecord]) -> dict[str, list[TaskRecord]]:
    groups: defaultdict[str, list[TaskRecord]] = defaultdict(list)
    for task in tasks:
        groups[task["status"]].append(task)
    return dict(groups)


def group_by_assignee_and_priority(
    tasks: Iterable[TaskRecord],
) -> dict[str, dict[str, list[str]]]:
    """Вкладене групування: виконавець → пріоритет → назви."""
    groups: defaultdict[str, defaultdict[str, list[str]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for task in tasks:
        groups[task["assignee"]][task["priority"]].append(task["title"])
    return {assignee: dict(items) for assignee, items in groups.items()}


def run_pipeline(tasks: list[TaskRecord], *steps: Step) -> list[TaskRecord]:
    """Послідовно застосовує кроки обробки."""
    result = tasks
    for step in steps:
        result = step(result)
    return result
