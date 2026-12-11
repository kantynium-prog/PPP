"""Генерація тестового CSV зі списком завдань і контрольованою часткою помилок."""

import csv
import random
from pathlib import Path

from task_manager.models import PRIORITIES, STATUSES

HEADER = ("task_id", "title", "description", "priority", "status")
ACTIONS = ("Перевірити", "Оновити", "Описати", "Виправити", "Додати")
OBJECTS = ("форму входу", "звіт", "пошук", "сторінку профілю", "резервну копію")


def generate_tasks(
    path: Path, count: int, *, seed: int = 42, invalid_every: int = 100
) -> None:
    """Кожен invalid_every-й запис пошкоджено (0 — без помилок)."""
    rng = random.Random(seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(HEADER)
        for index in range(1, count + 1):
            status = rng.choice(STATUSES)
            if invalid_every and index % invalid_every == 0:
                status = rng.choice(("", "closed", "невідомо"))
            writer.writerow(
                (
                    index,
                    f"{rng.choice(ACTIONS)} {rng.choice(OBJECTS)}",
                    f"Завдання із синтетичного набору № {index}",
                    rng.choice(PRIORITIES),
                    status,
                )
            )
