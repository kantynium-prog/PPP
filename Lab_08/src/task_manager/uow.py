"""Unit of Work: одна бізнес-операція — одна транзакція."""

from types import TracebackType
from typing import Self

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from task_manager.exceptions import ConstraintError
from task_manager.repositories import TaskRepository, UserRepository


class UnitOfWork:
    """Без явного commit() усі зміни відкочуються під час виходу з with."""

    def __init__(self, factory: sessionmaker[Session]) -> None:
        self._factory = factory

    def __enter__(self) -> Self:
        self._session = self._factory()
        self.users = UserRepository(self._session)
        self.tasks = TaskRepository(self._session)
        return self

    def commit(self) -> None:
        self._session.commit()

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            self._session.rollback()
        # close() також відкочує незавершену транзакцію, але не робить
        # прочитані об'єкти застарілими, тож їх можна повернути назовні
        self._session.close()
        if isinstance(exc, IntegrityError):
            raise ConstraintError(f"Порушено обмеження бази: {exc.orig}") from exc
