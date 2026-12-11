"""Repository Pattern: усі ORM-запити зібрано тут. Commit виконує UnitOfWork."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any, Generic, Literal, TypeVar

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from task_manager.database import Base
from task_manager.exceptions import NotFoundError
from task_manager.models import Task, User

T = TypeVar("T", bound=Base)
SortField = Literal["id", "title", "priority", "deadline"]

# за алфавітом high < low < medium, тому порядок важливості задано явно
PRIORITY_ORDER = case({"low": 1, "medium": 2, "high": 3}, value=Task.priority)


@dataclass(frozen=True, slots=True)
class TaskFilter:
    status: str | None = None
    priority: str | None = None
    user_id: int | None = None
    text: str | None = None


@dataclass(frozen=True, slots=True)
class UserStatistics:
    user: str
    tasks: int
    completed: int


class Repository(Generic[T]):
    model: type[T]

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, item: T) -> T:
        self.session.add(item)
        self.session.flush()  # одразу отримує id і перевіряє обмеження
        return item

    def get(self, item_id: int) -> T:
        item = self.session.get(self.model, item_id)
        if item is None:
            raise NotFoundError(f"{self.model.__name__} з id={item_id} не знайдено")
        return item

    def delete(self, item_id: int) -> None:
        self.session.delete(self.get(item_id))
        self.session.flush()


class UserRepository(Repository[User]):
    model = User

    def all(self) -> Sequence[User]:
        return self.session.scalars(select(User).order_by(User.name)).all()

    def statistics(self) -> list[UserStatistics]:
        """LEFT JOIN залишає й користувачів без завдань."""
        statement = (
            select(
                User.name,
                func.count(Task.id),
                func.count(case((Task.status == "done", 1))),
            )
            .outerjoin(User.tasks)
            .group_by(User.id)
            .order_by(func.count(Task.id).desc(), User.name)
        )
        rows = self.session.execute(statement)
        return [UserStatistics(name, total, done) for name, total, done in rows]


class TaskRepository(Repository[Task]):
    model = Task

    def search(
        self,
        criteria: TaskFilter,
        *,
        sort: SortField = "id",
        descending: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> Sequence[Task]:
        statement = select(Task)
        if criteria.status:
            statement = statement.where(Task.status == criteria.status)
        if criteria.priority:
            statement = statement.where(Task.priority == criteria.priority)
        if criteria.user_id is not None:
            statement = statement.where(Task.user_id == criteria.user_id)
        if criteria.text:
            query = criteria.text.strip().casefold()
            statement = statement.where(
                or_(
                    func.casefold(Task.title).contains(query, autoescape=True),
                    func.casefold(Task.description).contains(query, autoescape=True),
                )
            )
        column: Any = PRIORITY_ORDER if sort == "priority" else getattr(Task, sort)
        order = (column.desc() if descending else column.asc()).nulls_last()
        statement = statement.order_by(order, Task.id).limit(limit).offset(offset)
        return self.session.scalars(statement).all()

    def overdue(self, today: date) -> Sequence[Task]:
        """Невиконані завдання, термін яких минув."""
        statement = (
            select(Task)
            .where(Task.deadline < today, Task.status != "done")
            .order_by(Task.deadline, Task.id)
        )
        return self.session.scalars(statement).all()

    def count_by_status(self) -> dict[str, int]:
        statement = select(Task.status, func.count()).group_by(Task.status)
        counts = {status: count for status, count in self.session.execute(statement)}
        return {name: counts.get(name, 0) for name in ("todo", "in_progress", "done")}
