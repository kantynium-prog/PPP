"""Точка входу: python -m task_manager.main [config.yaml]."""

import logging
import sys
from pathlib import Path

from task_manager.config import load_config
from task_manager.exceptions import ApplicationError
from task_manager.logging_config import configure_logging
from task_manager.services import run_import

logger = logging.getLogger(__name__)


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "config.yaml")
    try:
        config = load_config(path)
        configure_logging(config.logging)
        statistics, exported = run_import(config)
    except ApplicationError as error:
        logger.error("Роботу зупинено: %s", error)
        raise SystemExit(1) from error
    logger.info(
        "Усього: %s, коректних: %s, некоректних: %s, експортовано: %s",
        statistics.total,
        statistics.valid,
        statistics.invalid,
        exported,
    )
    logger.info("За статусом: %s", dict(statistics.statuses))


if __name__ == "__main__":
    main()
