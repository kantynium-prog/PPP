import sqlite3
from pathlib import Path

import pytest

from task_manager import dbapi
from task_manager.exceptions import NotFoundError, TransitionError
from task_manager.services import TaskService


def test_batch_status_is_committed(service: TaskService) -> None:
    assert service.change_statuses([3, 4], "in_progress") == 2
    assert service.count_by_status()["in_progress"] == 3


def test_forbidden_transition_rolls_back_batch(service: TaskService) -> None:
    """Завдання 2 можна завершити, а 5 ще не розпочато."""
    with pytest.raises(TransitionError):
        service.change_statuses([2, 5], "done")
    assert service.get_task(2).status == "in_progress"


def test_unknown_task_rolls_back_reassignment(service: TaskService) -> None:
    with pytest.raises(NotFoundError):
        service.reassign([1, 99], user_id=3)
    assert service.get_task(1).user_id == 1
    assert service.reassign([1, 2], user_id=3) == 2
    assert len(service.tasks_of_user(3)) == 3


def test_dbapi_commit_and_rollback(service: TaskService, database: Path) -> None:
    with dbapi.connect(database) as connection:
        dbapi.set_priority(connection, [4, 6], "medium")
        with pytest.raises(NotFoundError):
            dbapi.set_priority(connection, [4, 99], "high")
        with pytest.raises(sqlite3.IntegrityError):
            dbapi.set_priority(connection, [4], "urgent")
    assert service.get_task(4).priority == "medium"
    assert service.get_task(6).priority == "medium"
