from pathlib import Path

from sqlalchemy import inspect

from task_manager import dbapi
from task_manager.database import Base, make_engine
from task_manager.migrate import downgrade, upgrade


def columns(path: Path) -> set[str]:
    with dbapi.connect(path) as connection:
        return {row[1] for row in connection.execute("PRAGMA table_info(tasks)")}


def test_deadline_migration_preserves_data(tmp_path: Path) -> None:
    path = tmp_path / "migration.db"
    url = f"sqlite:///{path.as_posix()}"
    upgrade(url, "0001")
    assert "deadline" not in columns(path)
    with dbapi.connect(path) as connection:
        dbapi.add_task(connection, "Старе завдання", "high")
    upgrade(url)
    assert "deadline" in columns(path)
    downgrade(url, "0001")
    assert "deadline" not in columns(path)
    with dbapi.connect(path) as connection:
        rows = dbapi.filter_tasks(connection, "todo", "high")
    assert rows == [(1, "Старе завдання", "high", "todo")]


def test_migrations_match_models(database: Path) -> None:
    engine = make_engine(f"sqlite:///{database.as_posix()}")
    inspector = inspect(engine)
    for table in Base.metadata.sorted_tables:
        actual = {column["name"] for column in inspector.get_columns(table.name)}
        assert actual == set(table.columns.keys())
    engine.dispose()
