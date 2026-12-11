"""Генерація списку завдань для експериментів."""

import csv
import random
from pathlib import Path

PRIORITIES = ("low", "medium", "high")
STATUSES = ("todo", "in_progress", "done")


def generate_tasks(path: Path, valid: int, invalid: int = 0, *, seed: int = 42) -> None:
    """Некоректні записи рівномірно розподілено серед коректних."""
    rng = random.Random(seed)
    total = valid + invalid
    step = total // invalid if invalid else 0
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("task_id", "title", "description", "priority", "status"))
        for number in range(1, total + 1):
            broken = bool(step) and number % step == 0 and number // step <= invalid
            writer.writerow(
                (
                    number,
                    f"Завдання {number}",
                    f"Опис завдання {number}",
                    rng.choice(PRIORITIES),
                    "unknown" if broken else rng.choice(STATUSES),
                )
            )
