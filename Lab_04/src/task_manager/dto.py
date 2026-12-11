"""Зовнішнє представлення завдання та його перетворення."""

from typing import NotRequired, TypedDict

from task_manager.exceptions import InvalidValueError
from task_manager.models import Assignee, BugTask, FeatureTask, Task
from task_manager.value_objects import Estimate, Priority, Status


class TaskPayload(TypedDict):
    id: int
    title: str
    description: str
    assignee_id: int
    assignee: str
    priority: str
    status: str
    hours: int
    steps: NotRequired[str]
    acceptance: NotRequired[str]


def task_from_payload(data: TaskPayload) -> Task:
    """Фабрика: наявність steps або acceptance визначає підклас."""
    try:
        priority = Priority[data["priority"].upper()]
        status = Status(data["status"])
    except (KeyError, ValueError) as error:
        raise InvalidValueError(f"Невідоме значення: {error}") from error
    id, title, description = data["id"], data["title"], data["description"]
    assignee = Assignee(data["assignee_id"], data["assignee"])
    hours = Estimate(data["hours"])
    if "steps" in data:
        return BugTask(
            id, title, assignee, priority, hours, data["steps"], description, status
        )
    if "acceptance" in data:
        return FeatureTask(
            id,
            title,
            assignee,
            priority,
            hours,
            data["acceptance"],
            description,
            status,
        )
    return Task(id, title, assignee, priority, hours, description, status)


def task_to_payload(task: Task) -> TaskPayload:
    payload: TaskPayload = {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "assignee_id": task.assignee.id,
        "assignee": task.assignee.name,
        "priority": task.priority.label,
        "status": task.status.value,
        "hours": task.estimate.hours,
    }
    if isinstance(task, BugTask):
        payload["steps"] = task.steps
    elif isinstance(task, FeatureTask):
        payload["acceptance"] = task.acceptance
    return payload
