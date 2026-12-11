"""Налаштування журналу з ротацією файлів."""

import logging
from logging.handlers import RotatingFileHandler

from task_manager.models import LoggingConfig


def configure_logging(config: LoggingConfig) -> None:
    config.path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=config.level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            RotatingFileHandler(
                config.path,
                maxBytes=config.max_bytes,
                backupCount=config.backup_count,
                encoding="utf-8",
            ),
            logging.StreamHandler(),
        ],
        force=True,
    )
