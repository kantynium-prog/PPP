"""Точка входу: міграції, демонстраційні дані та запуск сервера."""

import logging
from pathlib import Path

import uvicorn
from sqlalchemy.engine import make_url

from task_manager import demo_data
from task_manager.config import Settings, get_settings
from task_manager.database import make_engine, make_session_factory
from task_manager.logging_config import configure_logging
from task_manager.migrate import upgrade
from task_manager.services import TaskService

logger = logging.getLogger(__name__)


def prepare_database(settings: Settings) -> None:
    """Застосовує міграції та за потреби наповнює порожню базу."""
    url = make_url(settings.database_url)
    if url.get_backend_name() == "sqlite" and url.database:
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)
    upgrade(settings.database_url)
    # адресу бази виводимо без пароля
    logger.info("Database is ready: %s", url.render_as_string(hide_password=True))
    if not settings.seed_demo_data:
        return
    engine = make_engine(settings.database_url)
    service = TaskService(make_session_factory(engine))
    if not service.list_users():
        demo_data.fill(service)
        logger.info("Demo data added: %s tasks", len(service.search()))
    engine.dispose()


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info("Starting %s (%s)", settings.app_name, settings.environment)
    prepare_database(settings)
    uvicorn.run(
        "task_manager.api:app",
        host=settings.host,
        port=settings.port,
        log_config=None,  # uvicorn використовує спільний формат журналу
    )


if __name__ == "__main__":
    main()
