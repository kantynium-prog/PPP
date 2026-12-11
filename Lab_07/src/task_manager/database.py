"""Підключення до бази даних."""

import os
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DEFAULT_URL = "sqlite:///data/tasks.db"


class Base(DeclarativeBase):
    pass


def database_url() -> str:
    return os.getenv("DATABASE_URL", DEFAULT_URL)


def configure_sqlite(connection: Any) -> None:
    """Вмикає зовнішні ключі та пошук кирилицею без урахування регістру."""
    connection.execute("PRAGMA foreign_keys = ON")
    # вбудовані lower() і LIKE в SQLite змінюють регістр лише латинських літер
    connection.create_function("casefold", 1, str.casefold, deterministic=True)


def make_engine(url: str | None = None, *, echo: bool = False) -> Engine:
    engine = create_engine(url or database_url(), echo=echo)

    @event.listens_for(engine, "connect")
    def on_connect(connection: Any, _record: Any) -> None:
        configure_sqlite(connection)

    return engine


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)
