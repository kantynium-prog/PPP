"""Сутності предметної області."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field

from task_manager.exceptions import DuplicateItemError, InvalidValueError
from task_manager.value_objects import Estimate, Priority, Status


@dataclass(frozen=True, slots=True)
class Assignee:
    id: int
    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidValueError("Ім'я виконавця не може бути порожнім")


class WorkItem(ABC):
    """Абстрактна одиниця роботи. Базовий клас для всіх завдань."""

    def __init__(self, id: int, title: str, description: str = "") -> None:
        self.id = id
        self.title = title  # присвоєння проходить через property
        self.description = description

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise InvalidValueError("Назва не може бути порожньою")
        self._title = cleaned

    @abstractmethod
    def describe(self) -> str:
        """Опис для звіту."""

    def __str__(self) -> str:
        return self.describe()


class Task(WorkItem):
    """Звичайне завдання. Статус змінює лише TaskService після перевірки правил."""

    def __init__(
        self,
        id: int,
        title: str,
        assignee: Assignee,
        priority: Priority,
        estimate: Estimate,
        description: str = "",
        status: Status = Status.TODO,
    ) -> None:
        super().__init__(id, title, description)
        self.assignee = assignee
        self.priority = priority
        self.estimate = estimate
        self.status = status

    @property
    def is_done(self) -> bool:
        return self.status is Status.DONE

    def describe(self) -> str:
        return (
            f"#{self.id} {self.title} [{self.priority.label}, {self.status}] "
            f"— {self.assignee.name}, {self.estimate}"
        )

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self.id}, title={self.title!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Task):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)


class BugTask(Task):
    """Помилка є завданням (is-a) з кроками для відтворення."""

    def __init__(
        self,
        id: int,
        title: str,
        assignee: Assignee,
        priority: Priority,
        estimate: Estimate,
        steps: str,
        description: str = "",
        status: Status = Status.TODO,
    ) -> None:
        super().__init__(id, title, assignee, priority, estimate, description, status)
        if not steps.strip():
            raise InvalidValueError("Для помилки потрібні кроки відтворення")
        self.steps = steps

    def describe(self) -> str:
        return f"{super().describe()}; помилка: {self.steps}"


class FeatureTask(Task):
    """Нова можливість із критерієм приймання."""

    def __init__(
        self,
        id: int,
        title: str,
        assignee: Assignee,
        priority: Priority,
        estimate: Estimate,
        acceptance: str,
        description: str = "",
        status: Status = Status.TODO,
    ) -> None:
        super().__init__(id, title, assignee, priority, estimate, description, status)
        if not acceptance.strip():
            raise InvalidValueError("Для можливості потрібен критерій приймання")
        self.acceptance = acceptance

    def describe(self) -> str:
        return f"{super().describe()}; готово, коли {self.acceptance}"


@dataclass
class TaskBoard:
    """Іменована дошка: колекція завдань із поведінкою контейнера Python."""

    name: str
    _tasks: list[Task] = field(default_factory=list)

    def add(self, task: Task) -> None:
        if task in self:
            raise DuplicateItemError(f"Завдання № {task.id} вже є на «{self.name}»")
        self._tasks.append(task)

    @property
    def total_estimate(self) -> Estimate:
        return sum((task.estimate for task in self._tasks), start=Estimate(0))

    def __len__(self) -> int:
        return len(self._tasks)

    def __iter__(self) -> Iterator[Task]:
        return iter(self._tasks)

    def __contains__(self, task: object) -> bool:
        return task in self._tasks

    def __getitem__(self, index: int) -> Task:
        return self._tasks[index]


class Project:
    """Проєкт складається (has-a) з декількох дощок."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._boards: dict[str, TaskBoard] = {}

    def board(self, name: str) -> TaskBoard:
        """Повертає наявну дошку або створює нову."""
        return self._boards.setdefault(name, TaskBoard(name))

    @property
    def boards(self) -> tuple[TaskBoard, ...]:
        return tuple(self._boards.values())

    def __len__(self) -> int:
        return sum(len(board) for board in self.boards)
