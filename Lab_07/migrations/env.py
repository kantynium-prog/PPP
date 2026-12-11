"""Середовище Alembic: підключення до бази та метадані моделей."""

import os

from alembic import context

from task_manager import models  # noqa: F401  (реєструє таблиці в Base.metadata)
from task_manager.database import Base, make_engine

config = context.config


def database_url() -> str:
    url = os.getenv("DATABASE_URL") or config.get_main_option("sqlalchemy.url")
    assert url is not None
    return url


def run_migrations() -> None:
    engine = make_engine(config.attributes.get("database_url") or database_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
