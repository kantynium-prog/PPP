"""Створення демонстраційної бази та запуск сервера."""

from pathlib import Path

import uvicorn

from task_manager import demo_data
from task_manager.database import (
    DEFAULT_URL,
    database_url,
    make_engine,
    make_session_factory,
)
from task_manager.migrate import upgrade
from task_manager.services import TaskService


def prepare_database(url: str) -> None:
    """Застосовує міграції та наповнює порожню базу."""
    if url == DEFAULT_URL:
        Path("data").mkdir(exist_ok=True)
    upgrade(url)
    engine = make_engine(url)
    service = TaskService(make_session_factory(engine))
    if not service.list_users():
        demo_data.fill(service)
    engine.dispose()


def main() -> None:
    prepare_database(database_url())
    uvicorn.run("task_manager.api:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
