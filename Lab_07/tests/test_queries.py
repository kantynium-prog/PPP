from datetime import date, timedelta
from pathlib import Path

import pytest

from task_manager import dbapi
from task_manager.repositories import TaskFilter
from task_manager.services import TaskService
from tests.conftest import TODAY


@pytest.mark.parametrize(
    ("criteria", "ids"),
    [
        (TaskFilter(status="todo"), [3, 4, 5, 6]),
        (TaskFilter(priority="high"), [1, 2, 3]),
        (TaskFilter(status="todo", priority="high"), [3]),
        (TaskFilter(user_id=2), [2, 5]),
        (TaskFilter(text="ТЕСТ"), [3]),
        (TaskFilter(text="rollback"), [3]),
        (TaskFilter(text="%"), []),
    ],
    ids=["status", "priority", "both", "user", "title", "description", "wildcard"],
)
def test_filters(service: TaskService, criteria: TaskFilter, ids: list[int]) -> None:
    assert [task.id for task in service.search(criteria)] == ids


def test_priority_is_sorted_by_importance(service: TaskService) -> None:
    found = service.search(sort="priority", descending=True, limit=4)
    assert [task.priority for task in found] == ["high", "high", "high", "medium"]


def test_tasks_without_deadline_are_last(service: TaskService) -> None:
    assert service.search(sort="deadline")[-1].id == 6
    assert service.search(sort="deadline", descending=True)[-1].id == 6


def test_pagination(service: TaskService) -> None:
    assert [task.id for task in service.search(limit=2, offset=3)] == [4, 5]


def test_status_counts(service: TaskService) -> None:
    assert service.count_by_status() == {"todo": 4, "in_progress": 1, "done": 1}
    assert service.count_completed() == (1, 5)


def test_overdue_query(service: TaskService) -> None:
    """Виконане завдання 1 теж має минулий термін, але не є простроченим."""
    assert [task.id for task in service.overdue(TODAY)] == [2, 3]
    assert [task.id for task in service.overdue(TODAY - timedelta(days=1))] == [2]
    assert service.overdue(date(2026, 1, 1)) == []


def test_user_statistics_include_idle_users(service: TaskService) -> None:
    service.add_user("Без завдань")
    rows = service.user_statistics()
    assert [(row.tasks, row.completed) for row in rows] == [
        (2, 0),
        (2, 1),
        (1, 0),
        (0, 0),
    ]


def test_empty_database(empty: TaskService) -> None:
    assert empty.count_completed() == (0, 0)
    assert empty.overdue() == []
    assert empty.user_statistics() == []


def test_dbapi_parameterized_filter(service: TaskService, database: Path) -> None:
    attack = "x' OR '1'='1"
    with dbapi.connect(database) as connection:
        rows = dbapi.filter_tasks(connection, "todo", "high")
        assert rows == [(3, "Написати тести", "high", "todo")]
        assert dbapi.filter_tasks(connection, "todo", attack) == []
        assert len(dbapi.filter_tasks_unsafe(connection, "todo", attack)) == 6
