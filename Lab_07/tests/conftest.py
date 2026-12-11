"""Кожен тест працює з власною тимчасовою базою, створеною міграціями."""

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import Engine

from task_manager import demo_data
from task_manager.database import make_engine, make_session_factory
from task_manager.migrate import upgrade
from task_manager.services import TaskService

TODAY = date(2026, 5, 20)


@pytest.fixture
def database(tmp_path: Path) -> Path:
    path = tmp_path / "test.db"
    upgrade(f"sqlite:///{path.as_posix()}")
    return path


@pytest.fixture
def engine(database: Path) -> Iterator[Engine]:
    engine = make_engine(f"sqlite:///{database.as_posix()}")
    yield engine
    engine.dispose()


@pytest.fixture
def empty(engine: Engine) -> TaskService:
    return TaskService(make_session_factory(engine))


@pytest.fixture
def service(empty: TaskService) -> TaskService:
    """База з трьома користувачами та шістьма завданнями."""
    demo_data.fill(empty, TODAY)
    return empty
