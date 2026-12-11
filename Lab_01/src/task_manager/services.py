"""Бізнес-логіка керування завданнями."""

from task_manager.exceptions import DuplicateTaskError, TaskNotFoundError
from task_manager.models import Priority, Status, Task


def create_task(
    tasks: list[Task], title: str, description: str, priority: Priority
) -> Task:
    """Додає завдання зі статусом todo та наступним вільним номером."""
    if any(not t.is_done and t.title.casefold() == title.casefold() for t in tasks):
        raise DuplicateTaskError(f"Незавершене завдання вже існує: «{title}»")
    next_id = max((task.id for task in tasks), default=0) + 1
    task = Task(next_id, title, description, priority)
    tasks.append(task)
    return task


def get_task(tasks: list[Task], task_id: int) -> Task:
    for task in tasks:
        if task.id == task_id:
            return task
    raise TaskNotFoundError(f"Завдання № {task_id} не знайдено")


def change_status(tasks: list[Task], task_id: int, status: Status) -> Task:
    task = get_task(tasks, task_id)
    task.status = status
    return task


def filter_tasks(
    tasks: list[Task],
    *,
    status: Status | None = None,
    priority: Priority | None = None,
) -> list[Task]:
    """Критерій зі значенням None не враховується."""
    return [
        task
        for task in tasks
        if (status is None or task.status is status)
        and (priority is None or task.priority is priority)
    ]


def search_tasks(tasks: list[Task], text: str) -> list[Task]:
    """Шукає текст у назві та описі без урахування регістру."""
    query = text.strip().casefold()
    return [
        task
        for task in tasks
        if query in task.title.casefold() or query in task.description.casefold()
    ]


def count_completed(tasks: list[Task]) -> tuple[int, int]:
    """Повертає кількість виконаних і невиконаних завдань."""
    done = sum(task.is_done for task in tasks)
    return done, len(tasks) - done


def sort_by_priority(tasks: list[Task]) -> list[Task]:
    return sorted(tasks, key=lambda task: (-task.priority.weight, task.id))
