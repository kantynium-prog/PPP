"""Правила роботи із завданнями (реалізації TaskPolicy)."""

from collections.abc import Sequence

from task_manager.exceptions import PolicyViolationError
from task_manager.models import Task
from task_manager.protocols import TaskPolicy
from task_manager.value_objects import Status

TRANSITIONS: dict[Status, frozenset[Status]] = {
    Status.TODO: frozenset({Status.IN_PROGRESS}),
    Status.IN_PROGRESS: frozenset({Status.TODO, Status.DONE}),
    Status.DONE: frozenset({Status.IN_PROGRESS}),
}


class WorkflowPolicy:
    """Дозволяє лише переходи з таблиці: todo ↔ in_progress ↔ done."""

    def check(self, task: Task, status: Status, tasks: Sequence[Task]) -> None:
        if status not in TRANSITIONS[task.status]:
            raise PolicyViolationError(
                f"Завдання № {task.id}: перехід {task.status} → {status} заборонено"
            )


class WorkLimitPolicy:
    """Обмежує кількість одночасно розпочатих завдань одного виконавця."""

    def __init__(self, limit: int) -> None:
        self._limit = limit

    def check(self, task: Task, status: Status, tasks: Sequence[Task]) -> None:
        if status is not Status.IN_PROGRESS:
            return
        active = sum(
            other.status is Status.IN_PROGRESS and other.assignee == task.assignee
            for other in tasks
        )
        if active >= self._limit:
            raise PolicyViolationError(
                f"{task.assignee.name}: у роботі вже {active}, ліміт {self._limit}"
            )


class CombinedPolicy:
    """Composition: перевіряє всі вкладені правила по черзі."""

    def __init__(self, *policies: TaskPolicy) -> None:
        self._policies = policies

    def check(self, task: Task, status: Status, tasks: Sequence[Task]) -> None:
        for policy in self._policies:
            policy.check(task, status, tasks)
