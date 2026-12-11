"""Прикладний шар: сценарії роботи із завданнями."""

from task_manager.criteria import SearchCriterion
from task_manager.models import Project, Task
from task_manager.protocols import (
    Exporter,
    Notifier,
    TaskPolicy,
    TaskSource,
    TaskStorage,
)
from task_manager.value_objects import Status


class TaskService:
    """Створює завдання та змінює їх статус за правилами TaskPolicy."""

    def __init__(
        self,
        storage: TaskStorage,
        project: Project,
        policy: TaskPolicy,
        notifier: Notifier,
    ) -> None:
        self._storage = storage
        self._project = project
        self._policy = policy
        self._notifier = notifier

    def create(self, task: Task, board: str) -> None:
        self._storage.add(task)
        self._project.board(board).add(task)
        self._notifier.notify(f"Створено «{task.title}» на дошці «{board}»")

    def change_status(self, task_id: int, status: Status) -> Task:
        task = self._storage.get(task_id)
        self._policy.check(task, status, self._storage.all())
        previous, task.status = task.status, status
        self._notifier.notify(f"«{task.title}»: {previous} → {status}")
        return task


class ReportingService:
    """Пошук і звіти; формат звіту визначає переданий Exporter."""

    def __init__(self, source: TaskSource, exporter: Exporter) -> None:
        self._source = source
        self._exporter = exporter

    def search(self, criterion: SearchCriterion) -> list[Task]:
        return [task for task in self._source.all() if criterion.matches(task)]

    def count_completed(self) -> tuple[int, int]:
        """Кількість виконаних і невиконаних завдань."""
        tasks = self._source.all()
        done = sum(task.is_done for task in tasks)
        return done, len(tasks) - done

    def report(self, criterion: SearchCriterion) -> str:
        return self._exporter.export(self.search(criterion))
