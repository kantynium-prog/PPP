"""Різновиди завдань і їх створення з перевіркою."""

from dataclasses import dataclass

from task_manager.exceptions import RecordValidationError
from task_manager.models import ProcessingConfig, Task
from task_manager.validators import parse_task


@dataclass(frozen=True, slots=True)
class BugTask(Task):
    """Помилка з кроками для відтворення."""

    steps: str


@dataclass(frozen=True, slots=True)
class FeatureTask(Task):
    """Нова можливість із критерієм приймання."""

    acceptance: str


def create_task(
    task_id: int,
    title: str,
    priority: str,
    *,
    rules: ProcessingConfig,
    description: str = "",
    steps: str | None = None,
    acceptance: str | None = None,
) -> Task:
    """Нове завдання завжди має статус todo; steps або acceptance задає різновид."""
    if steps is not None and acceptance is not None:
        raise ValueError("Завдання не може бути і помилкою, і новою можливістю")
    base = parse_task(
        {
            "task_id": task_id,
            "title": title,
            "description": description,
            "priority": priority,
            "status": "todo",
        },
        record_number=1,
        rules=rules,
    )
    fields = (base.task_id, base.title, base.description, base.priority, base.status)
    for name, value in (("steps", steps), ("acceptance", acceptance)):
        if value is not None and not value.strip():
            raise RecordValidationError(
                f"Поле {name} порожнє", record_number=1, field=name
            )
    if steps is not None:
        return BugTask(*fields, steps)
    if acceptance is not None:
        return FeatureTask(*fields, acceptance)
    return base
