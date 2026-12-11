"""Відтворювані дані та читання завдань із декількох джерел."""

import csv
import random
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from time import sleep

from task_manager.models import Task

# фіксована дата: результати не залежать від дня запуску
TODAY = date(2026, 6, 1)
PRIORITIES = ("low", "medium", "high")
STATUSES = ("todo", "in_progress", "done")
ASSIGNEES_COUNT = 1_000


def generate_tasks(count: int, seed: int = 42) -> list[Task]:
    rng = random.Random(seed)
    return [
        Task(
            task_id=number,
            title=f"Завдання {number}",
            priority=rng.choice(PRIORITIES),
            status=rng.choice(STATUSES),
            assignee=f"Виконавець {rng.randint(1, ASSIGNEES_COUNT)}",
            hours=rng.randint(1, 80),
            deadline=TODAY + timedelta(days=rng.randint(-30, 60)),
        )
        for number in range(1, count + 1)
    ]


def write_parts(tasks: list[Task], directory: Path, parts: int) -> list[Path]:
    """Розкладає завдання на декілька CSV-файлів."""
    paths = []
    for index in range(parts):
        path = directory / f"part_{index}.csv"
        with path.open("w", encoding="utf-8", newline="") as file:
            csv.writer(file).writerows(
                (
                    t.task_id,
                    t.title,
                    t.priority,
                    t.status,
                    t.assignee,
                    t.hours,
                    t.deadline,
                )
                for t in tasks[index::parts]
            )
        paths.append(path)
    return paths


def read_part(path: Path, latency: float = 0.0) -> list[Task]:
    """latency імітує затримку мережевого сховища."""
    sleep(latency)
    with path.open(encoding="utf-8", newline="") as file:
        return [
            Task(
                int(task_id),
                title,
                priority,
                status,
                assignee,
                int(hours),
                date.fromisoformat(deadline),
            )
            for task_id, title, priority, status, assignee, hours, deadline in (
                csv.reader(file)
            )
        ]


def read_sequential(paths: Iterable[Path], latency: float = 0.0) -> list[Task]:
    return [task for path in paths for task in read_part(path, latency)]


def read_threads(
    paths: Iterable[Path], latency: float = 0.0, workers: int = 8
) -> list[Task]:
    with ThreadPoolExecutor(max_workers=workers) as executor:
        parts = executor.map(lambda path: read_part(path, latency), paths)
        return [task for part in parts for task in part]
