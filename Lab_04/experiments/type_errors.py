"""Навмисні помилки типів. Перевірка: mypy experiments/type_errors.py."""

from task_manager.models import Assignee, Task
from task_manager.repositories import InMemoryRepository

task_id: int = "1"


def total_hours() -> int:
    return "8"


tasks = InMemoryRepository[Task]()
tasks.add(Assignee(1, "Олена Коваль"))
