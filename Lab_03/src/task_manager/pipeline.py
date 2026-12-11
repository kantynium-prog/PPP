"""Складання стадій у лінивий конвеєр."""

import json
from collections.abc import Iterable, Iterator
from itertools import chain, islice
from pathlib import Path

from task_manager.filters import filter_tasks, validate_tasks
from task_manager.models import StreamStats, TaskRecord
from task_manager.parsers import clean_lines, parse_rows
from task_manager.readers import read_lines
from task_manager.transformations import normalize_titles


def build_pipeline(
    *paths: Path,
    status: str | None = None,
    priority: str | None = None,
    stats: StreamStats | None = None,
) -> Iterator[TaskRecord]:
    """read → clean → parse → validate → filter → transform."""
    rows = chain.from_iterable(
        parse_rows(clean_lines(read_lines(path))) for path in paths
    )
    valid = validate_tasks(rows, stats)
    return normalize_titles(filter_tasks(valid, status=status, priority=priority))


def first_incomplete(path: Path, count: int) -> list[TaskRecord]:
    """Перші N невиконаних завдань; решта файла не читається."""
    tasks = build_pipeline(path)
    return list(islice((task for task in tasks if task.status != "done"), count))


def export_jsonl(tasks: Iterable[TaskRecord], path: Path) -> int:
    """Потоковий експорт: один JSON-об'єкт на рядок."""
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as file:
        for task in tasks:
            count += 1
            file.write(json.dumps(task._asdict(), ensure_ascii=False) + "\n")
    return count
