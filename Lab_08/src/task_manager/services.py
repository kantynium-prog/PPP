"""Сценарії роботи із завданнями; кожен метод виконується в одній транзакції."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from task_manager.exceptions import TransitionError
from task_manager.models import TRANSITIONS, Task, User
from task_manager.repositories import SortField, TaskFilter, UserStatistics
from task_manager.uow import UnitOfWork


@dataclass(frozen=True, slots=True)
class NewTask:
    title: str
    description: str = ""
    priority: str = "medium"
    user_id: int | None = None
    deadline: date | None = None


def set_status(task: Task, status: str) -> None:
    if status not in TRANSITIONS[task.status]:
        raise TransitionError(
            f"Завдання № {task.id}: перехід {task.status} → {status} заборонено"
        )
    task.status = status


class TaskService:
    UPDATABLE = frozenset(
        {"title", "description", "priority", "status", "user_id", "deadline"}
    )

    def __init__(self, factory: sessionmaker[Session]) -> None:
        self._factory = factory

    def _uow(self) -> UnitOfWork:
        return UnitOfWork(self._factory)

    # --- користувачі ---

    def add_user(self, name: str) -> User:
        with self._uow() as uow:
            user = uow.users.add(User(name=name))
            uow.commit()
            return user

    def get_user(self, user_id: int) -> User:
        with self._uow() as uow:
            return uow.users.get(user_id)

    def list_users(self) -> Sequence[User]:
        with self._uow() as uow:
            return uow.users.all()

    def rename_user(self, user_id: int, name: str) -> User:
        with self._uow() as uow:
            user = uow.users.get(user_id)
            user.name = name
            uow.commit()
            return user

    def delete_user(self, user_id: int) -> None:
        """Завдання лишаються без виконавця: ON DELETE SET NULL."""
        with self._uow() as uow:
            uow.users.delete(user_id)
            uow.commit()

    # --- завдання ---

    def add_task(self, data: NewTask) -> Task:
        with self._uow() as uow:
            task = uow.tasks.add(
                Task(
                    title=data.title,
                    description=data.description,
                    priority=data.priority,
                    deadline=data.deadline,
                    user=None if data.user_id is None else uow.users.get(data.user_id),
                )
            )
            uow.commit()
            return task

    def get_task(self, task_id: int) -> Task:
        with self._uow() as uow:
            return uow.tasks.get(task_id)

    def update_task(self, task_id: int, **changes: Any) -> Task:
        """Змінює назву, опис, пріоритет, статус, виконавця або термін."""
        unknown = changes.keys() - self.UPDATABLE
        if unknown:
            raise ValueError(f"Невідомі поля: {', '.join(sorted(unknown))}")
        with self._uow() as uow:
            task = uow.tasks.get(task_id)
            if "user_id" in changes:
                user_id = changes.pop("user_id")
                task.user = None if user_id is None else uow.users.get(user_id)
            # повторне встановлення того самого статусу не є переходом
            status = changes.pop("status", task.status)
            if status != task.status:
                set_status(task, status)
            for field, value in changes.items():
                setattr(task, field, value)
            uow.commit()
            return task

    def delete_task(self, task_id: int) -> None:
        with self._uow() as uow:
            uow.tasks.delete(task_id)
            uow.commit()

    def change_statuses(self, task_ids: Iterable[int], status: str) -> int:
        """Статус змінюється в усіх завдань або в жодного."""
        with self._uow() as uow:
            tasks = [uow.tasks.get(task_id) for task_id in task_ids]
            for task in tasks:
                set_status(task, status)
            uow.commit()
            return len(tasks)

    def reassign(self, task_ids: Iterable[int], user_id: int) -> int:
        """Передає пакет завдань іншому виконавцю в одній транзакції."""
        with self._uow() as uow:
            user = uow.users.get(user_id)
            tasks = [uow.tasks.get(task_id) for task_id in task_ids]
            for task in tasks:
                task.user = user
            uow.commit()
            return len(tasks)

    # --- пошук і статистика ---

    def search(
        self,
        criteria: TaskFilter | None = None,
        *,
        sort: SortField = "id",
        descending: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> Sequence[Task]:
        with self._uow() as uow:
            return uow.tasks.search(
                criteria or TaskFilter(),
                sort=sort,
                descending=descending,
                limit=limit,
                offset=offset,
            )

    def tasks_of_user(self, user_id: int) -> Sequence[Task]:
        with self._uow() as uow:
            uow.users.get(user_id)
            return uow.tasks.search(TaskFilter(user_id=user_id))

    def overdue(self, today: date | None = None) -> Sequence[Task]:
        with self._uow() as uow:
            return uow.tasks.overdue(today or date.today())

    def count_by_status(self) -> dict[str, int]:
        with self._uow() as uow:
            return uow.tasks.count_by_status()

    def count_completed(self) -> tuple[int, int]:
        """Кількість виконаних і невиконаних завдань."""
        counts = self.count_by_status()
        return counts["done"], counts["todo"] + counts["in_progress"]

    def user_statistics(self) -> list[UserStatistics]:
        with self._uow() as uow:
            return uow.users.statistics()
