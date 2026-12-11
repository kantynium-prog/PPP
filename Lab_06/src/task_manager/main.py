"""Імпорт завдань, зміна статусу й експорт тих, що чекають."""

import logging
from pathlib import Path

from task_manager.board import ConsoleNotifier, TaskBoard, classify_progress
from task_manager.config import load_config
from task_manager.exceptions import ApplicationError
from task_manager.exporters import get_exporter
from task_manager.models import ImportStatistics
from task_manager.repository import InMemoryTaskRepository
from task_manager.services import import_tasks


def run(config_path: Path, finished_id: int) -> int:
    """Завершує вказане завдання та експортує ті, що залишилися в todo."""
    config = load_config(config_path)
    statistics = ImportStatistics()
    tasks = import_tasks(
        config.input_path, rules=config.processing, statistics=statistics
    )
    board = TaskBoard(
        InMemoryTaskRepository(tasks),
        ConsoleNotifier(),
        get_exporter(config.output.path),
    )
    print(f"Імпортовано: {statistics.valid}, пропущено: {statistics.invalid}")
    board.change_status(finished_id, "done")
    done, left = board.count_completed()
    state = classify_progress(board.completion_percent())
    print(f"Виконано: {done}, не виконано: {left} ({state})")
    for task in board.filter(status="todo"):
        print(f"  № {task.task_id} {task.title} [{task.priority}]")
    return board.export(config.output.path, status="todo")


def main() -> None:
    logging.basicConfig(level=logging.ERROR)
    try:
        exported = run(Path("config.yaml"), finished_id=3)
    except ApplicationError as error:
        print(f"Помилка: {error}")
        raise SystemExit(1) from error
    print(f"Експортовано завдань: {exported}")


if __name__ == "__main__":
    main()
