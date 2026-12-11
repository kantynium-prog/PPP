"""Виправлена версія type_errors.py."""

from task_manager.models import Assignee, Task
from task_manager.repositories import InMemoryRepository
from task_manager.value_objects import Estimate, Priority

task_id: int = 1


def total_hours() -> int:
    return 8


tasks = InMemoryRepository[Task]()
tasks.add(
    Task(
        task_id,
        "Описати API",
        Assignee(1, "Олена Коваль"),
        Priority.MEDIUM,
        Estimate(total_hours()),
    )
)
