"""Спільні fixtures."""

import logging
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from task_manager.models import ProcessingConfig, Task
from task_manager.repository import InMemoryTaskRepository

TaskFactory = Callable[..., Task]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Змінні середовища розробника не повинні впливати на тести."""
    monkeypatch.delenv("TASK_MANAGER_LOG_LEVEL", raising=False)


@pytest.fixture
def rules() -> ProcessingConfig:
    return ProcessingConfig(
        allowed_priorities=("low", "medium", "high"),
        allowed_statuses=("todo", "in_progress", "done"),
        skip_invalid=True,
    )


@pytest.fixture
def task_factory() -> TaskFactory:
    """Fixture factory: кожен виклик створює завдання з новим номером."""
    counter = iter(range(1, 1_000))

    def create(
        title: str = "Завдання",
        description: str = "",
        priority: str = "medium",
        status: str = "todo",
    ) -> Task:
        return Task(next(counter), title, description, priority, status)

    return create


@pytest.fixture
def tasks(task_factory: TaskFactory) -> list[Task]:
    return [
        task_factory("Створити модель", "Клас Task", "high", "done"),
        task_factory("Написати тести", "Модель і сервіси", "high", "in_progress"),
        task_factory("Оформити README", "Запуск", "low", "todo"),
        task_factory("Підготувати реліз", "Версія 1.0", "high", "todo"),
    ]


@pytest.fixture
def repository(tasks: list[Task]) -> InMemoryTaskRepository:
    return InMemoryTaskRepository(tasks)


@pytest.fixture
def tasks_csv(tmp_path: Path) -> Path:
    path = tmp_path / "tasks.csv"
    path.write_text(
        "task_id,title,description,priority,status\n"
        "1,Написати тести,Сервіси,high,in_progress\n"
        "2,Хибний статус,,high,closed\n"
        "3,Оформити README,,low,todo\n",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def config_path(tmp_path: Path, tasks_csv: Path) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(
        f"""schema_version: 1
input: {{path: "{tasks_csv.as_posix()}"}}
output:
  path: "{(tmp_path / "out" / "tasks.json").as_posix()}"
  errors_path: "{(tmp_path / "out" / "errors.csv").as_posix()}"
  backup: false
processing:
  allowed_priorities: [low, medium, high]
  allowed_statuses: [todo, in_progress, done]
  skip_invalid: true
logging:
  level: INFO
  path: "{(tmp_path / "logs" / "app.log").as_posix()}"
  max_bytes: 100000
  backup_count: 1
""",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def restore_logging() -> Iterator[None]:
    """Fixture із yield: повертає попередні handlers після тесту."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    for handler in root.handlers:
        if handler not in handlers:
            handler.close()
    root.handlers[:] = handlers
    root.setLevel(level)
