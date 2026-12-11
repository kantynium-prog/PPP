"""Context managers для операцій і атомарного запису."""

import logging
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter
from types import TracebackType
from typing import IO

logger = logging.getLogger(__name__)


class AtomicWriter:
    """Пише у тимчасовий файл і замінює ним цільовий лише після успіху.

    Якщо в блоці with виник виняток, попередній файл залишається недоторканим.
    """

    def __init__(self, path: Path, *, backup: bool = False) -> None:
        self._path = path
        self._backup = backup
        self._temporary = path.with_suffix(path.suffix + ".tmp")
        self._file: IO[str] | None = None

    def __enter__(self) -> IO[str]:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self._temporary.open("w", encoding="utf-8", newline="")
        return self._file

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        assert self._file is not None
        self._file.close()
        try:
            if exc_type is None:
                if self._backup and self._path.exists():
                    copy = self._path.with_suffix(self._path.suffix + ".bak")
                    shutil.copy2(self._path, copy)
                self._temporary.replace(self._path)
        finally:
            self._temporary.unlink(missing_ok=True)


@contextmanager
def logged_operation(name: str) -> Iterator[None]:
    """Записує в журнал початок, тривалість і збій операції."""
    logger.info("%s: початок", name)
    start = perf_counter()
    try:
        yield
    except Exception:
        logger.exception("%s: помилка", name)
        raise
    logger.info("%s: завершено за %.4f с", name, perf_counter() - start)
