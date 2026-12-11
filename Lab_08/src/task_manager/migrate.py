"""Запуск міграцій Alembic із Python."""

from pathlib import Path

from alembic import command
from alembic.config import Config

INI_PATH = Path(__file__).resolve().parents[2] / "alembic.ini"


def _config(url: str) -> Config:
    config = Config(str(INI_PATH))
    config.attributes["database_url"] = url
    return config


def upgrade(url: str, revision: str = "head") -> None:
    command.upgrade(_config(url), revision)


def downgrade(url: str, revision: str) -> None:
    command.downgrade(_config(url), revision)
