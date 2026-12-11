"""Робота з тією самою базою напряму через Python DB-API (sqlite3)."""

import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path

from task_manager.database import configure_sqlite
from task_manager.exceptions import NotFoundError

TaskRow = tuple[int, str, str, str]

FILTER_TASKS = """
SELECT id, title, priority, status
FROM tasks
WHERE status = ? AND priority = ?
ORDER BY id
"""


@contextmanager
def connect(path: Path | str) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(path)
    try:
        configure_sqlite(connection)
        yield connection
    finally:
        connection.close()


def filter_tasks(
    connection: sqlite3.Connection, status: str, priority: str
) -> list[TaskRow]:
    """Значення передаються окремо від SQL, тому ін'єкція неможлива."""
    return connection.execute(FILTER_TASKS, (status, priority)).fetchall()


def filter_tasks_unsafe(
    connection: sqlite3.Connection, status: str, priority: str
) -> list[TaskRow]:
    """АНТИПРИКЛАД для звіту: рядок користувача стає частиною SQL."""
    query = FILTER_TASKS.replace("?", "'{}'").format(status, priority)
    return connection.execute(query).fetchall()


def add_task(connection: sqlite3.Connection, title: str, priority: str) -> int:
    cursor = connection.execute(
        "INSERT INTO tasks (title, description, priority, status) "
        "VALUES (?, '', ?, 'todo')",
        (title, priority),
    )
    connection.commit()
    assert cursor.lastrowid is not None
    return cursor.lastrowid


def set_priority(
    connection: sqlite3.Connection, task_ids: Iterable[int], priority: str
) -> None:
    """Пакетна зміна пріоритету з явними commit і rollback."""
    try:
        for task_id in task_ids:
            cursor = connection.execute(
                "UPDATE tasks SET priority = ? WHERE id = ?", (priority, task_id)
            )
            if cursor.rowcount == 0:
                raise NotFoundError(f"Task з id={task_id} не знайдено")
        connection.commit()
    except (sqlite3.Error, NotFoundError):
        connection.rollback()
        raise


def schema(connection: sqlite3.Connection) -> list[str]:
    rows = connection.execute(
        "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL "
        "AND name NOT LIKE 'alembic%' ORDER BY rowid"
    )
    return [row[0] for row in rows]
