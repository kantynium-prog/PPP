"""Вхідний набір структурованих даних."""

import random
from typing import TypedDict


class TaskRecord(TypedDict):
    id: str
    title: str
    assignee: str
    priority: str
    status: str
    hours: int


# tuple: набір полів сталий і не повинен змінюватися під час роботи програми
FIELDS: tuple[str, ...] = ("id", "title", "assignee", "priority", "status", "hours")
PRIORITIES: tuple[str, ...] = ("low", "medium", "high")
STATUSES: tuple[str, ...] = ("todo", "in_progress", "done")


def _task(
    id: str, title: str, assignee: str, priority: str, status: str, hours: int
) -> TaskRecord:
    return {
        "id": id,
        "title": title,
        "assignee": assignee,
        "priority": priority,
        "status": status,
        "hours": hours,
    }


# list: порядок записів важливий, а склад колекції може змінюватися
TASKS: list[TaskRecord] = [
    _task("T-001", "Описати вимоги", "Олена Коваль", "high", "done", 6),
    _task("T-002", "Створити модель", "Ігор Мельник", "high", "done", 4),
    _task("T-003", "Додати валідацію", "Ігор Мельник", "medium", "in_progress", 3),
    _task("T-004", "Написати тести", "Марія Бойко", "high", "in_progress", 8),
    _task("T-005", "Оформити README", "Олена Коваль", "low", "todo", 2),
    _task("T-006", "Налаштувати CI", "Марія Бойко", "medium", "todo", 5),
    _task("T-007", "Виміряти швидкість", "Ігор Мельник", "low", "todo", 4),
    _task("T-008", "Підготувати реліз", "Олена Коваль", "high", "todo", 10),
]


def generate_tasks(count: int, seed: int = 42) -> list[TaskRecord]:
    """Відтворюваний синтетичний набір для benchmark."""
    rng = random.Random(seed)
    return [
        _task(
            f"T-{index:07d}",
            f"Завдання {index}",
            f"Виконавець {rng.randint(1, 500)}",
            rng.choice(PRIORITIES),
            rng.choice(STATUSES),
            rng.randint(1, 40),
        )
        for index in range(1, count + 1)
    ]
