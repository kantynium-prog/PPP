"""Порівняння eager і lazy: час, пам'ять, перший результат."""

import tracemalloc
from collections.abc import Callable, Iterator
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from task_manager.filters import find_by_id, validate_tasks
from task_manager.generator import generate_tasks
from task_manager.models import TaskRecord
from task_manager.parsers import parse_rows
from task_manager.readers import read_all_rows, read_lines

SIZES = (10_000, 100_000, 500_000)
EARLY_SIZE = 1_000_000
EARLY_ID = 1_001


def lazy_tasks(path: Path) -> Iterator[TaskRecord]:
    """Ті самі стадії, що й в eager-варіанті, але без проміжних списків."""
    return validate_tasks(parse_rows(read_lines(path)))


def eager_tasks(path: Path) -> list[TaskRecord]:
    return list(validate_tasks(read_all_rows(path)))


def eager_completed(path: Path) -> int:
    tasks = eager_tasks(path)
    return len([task for task in tasks if task.status == "done"])


def lazy_completed(path: Path) -> int:
    return sum(1 for task in lazy_tasks(path) if task.status == "done")


def elapsed(function: Callable[[], object], repeats: int = 3) -> float:
    times = []
    for _ in range(repeats):
        start = perf_counter()
        function()
        times.append(perf_counter() - start)
    return median(times)


def peak_memory(function: Callable[[], object]) -> float:
    """Пікова пам'ять Python-об'єктів, МБ."""
    tracemalloc.start()
    try:
        function()
        return tracemalloc.get_traced_memory()[1] / 1024 / 1024
    finally:
        tracemalloc.stop()


def compare(path: Path) -> tuple[float, float, float, float, float, float]:
    assert eager_completed(path) == lazy_completed(path)
    return (
        elapsed(lambda: eager_completed(path)),
        elapsed(lambda: lazy_completed(path)),
        peak_memory(lambda: eager_completed(path)),
        peak_memory(lambda: lazy_completed(path)),
        elapsed(lambda: eager_tasks(path)[0]),
        elapsed(lambda: next(lazy_tasks(path))),
    )


def main() -> None:
    with TemporaryDirectory() as directory:
        print("Records | Eager, s | Lazy, s | Eager, MB | Lazy, MB | First E/L, s")
        for size in SIZES:
            path = Path(directory) / f"{size}.csv"
            generate_tasks(path, size)
            row = compare(path)
            print(
                f"{size:>7} | {row[0]:8.3f} | {row[1]:7.3f} | {row[2]:9.2f} | "
                f"{row[3]:8.2f} | {row[4]:.4f} / {row[5]:.4f}"
            )

        path = Path(directory) / "early.csv"
        generate_tasks(path, EARLY_SIZE)
        eager = elapsed(lambda: find_by_id(eager_tasks(path), EARLY_ID), repeats=1)
        lazy = elapsed(lambda: find_by_id(lazy_tasks(path), EARLY_ID), repeats=1)
        print(f"\nEarly termination: task_id={EARLY_ID}, {EARLY_SIZE} records")
        print(f"eager = {eager:.4f} s, lazy = {lazy:.6f} s")


if __name__ == "__main__":
    main()
