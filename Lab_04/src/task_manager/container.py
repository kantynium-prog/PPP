"""Ручний DI-контейнер: єдине місце, де обираються реалізації."""

from dataclasses import dataclass

from task_manager.adapters import ConsoleNotifier, TextExporter
from task_manager.models import Project, Task
from task_manager.policies import CombinedPolicy, WorkflowPolicy, WorkLimitPolicy
from task_manager.protocols import Exporter, Notifier, TaskPolicy
from task_manager.repositories import InMemoryRepository
from task_manager.services import ReportingService, TaskService


@dataclass(frozen=True, slots=True)
class Application:
    project: Project
    tasks: InMemoryRepository[Task]
    service: TaskService
    reporting: ReportingService


def build_application(
    exporter: Exporter | None = None,
    notifier: Notifier | None = None,
    policy: TaskPolicy | None = None,
) -> Application:
    project = Project("Сайт кафедри")
    tasks = InMemoryRepository[Task]()
    policy = policy or CombinedPolicy(WorkflowPolicy(), WorkLimitPolicy(2))
    return Application(
        project=project,
        tasks=tasks,
        service=TaskService(tasks, project, policy, notifier or ConsoleNotifier()),
        reporting=ReportingService(tasks, exporter or TextExporter()),
    )
