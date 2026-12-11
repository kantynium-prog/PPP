"""Демонстрація потокового конвеєра завдань."""

from itertools import islice
from pathlib import Path

from task_manager.analytics import (
    calculate_statistics,
    count_by,
    id_gaps,
    running_completion,
)
from task_manager.batches import batched
from task_manager.filters import find_by_id, search_by_title
from task_manager.generator import generate_tasks
from task_manager.iterators import StatusPath, flatten_subtasks, task_codes
from task_manager.models import StreamStats
from task_manager.pipeline import build_pipeline, export_jsonl, first_incomplete
from task_manager.transformations import to_short

ROOT = Path.cwd()
SAMPLE = ROOT / "data" / "sample.csv"
LARGE = ROOT / "data" / "tasks_100k.csv"
OUTPUT = ROOT / "output" / "urgent.jsonl"


def demo_sample() -> None:
    stats = StreamStats()
    print("Коректні записи sample.csv:")
    for line in to_short(build_pipeline(SAMPLE, stats=stats)):
        print(" ", line)
    print(f"Коректних: {stats.valid}, пропущено: {stats.invalid}")

    rates = running_completion(build_pipeline(SAMPLE))
    print("Виконано, % (accumulate):", ", ".join(f"{rate:.0f}" for rate in rates))
    print("Пропуски номерів (pairwise):", *id_gaps(build_pipeline(SAMPLE)))


def demo_large() -> None:
    if not LARGE.exists():
        generate_tasks(LARGE, 100_000)
    print("\nПерші 3 невиконані завдання:")
    for line in to_short(first_incomplete(LARGE, 3)):
        print(" ", line)
    print("Пошук за ID 777 і за назвою «резервну»:")
    found = find_by_id(build_pipeline(LARGE), 777)
    by_title = islice(search_by_title(build_pipeline(LARGE), "резервну"), 2)
    for line in to_short([*([found] if found else []), *by_title]):
        print(" ", line)

    stats = StreamStats()
    result = calculate_statistics(build_pipeline(LARGE, stats=stats))
    print(f"\nОброблено: {stats.valid} коректних, {stats.invalid} некоректних")
    print(f"Виконано: {result.completed}, не виконано: {result.incomplete}")
    print(f"Частка виконаних: {result.completion_rate:.2f}%")

    sizes = [len(batch) for batch in batched(build_pipeline(LARGE), 25_000)]
    print("Розміри пакетів:", sizes)
    print("За статусом:", dict(count_by(build_pipeline(LARGE), "status")))
    print("За пріоритетом:", dict(count_by(build_pipeline(LARGE), "priority")))

    urgent = build_pipeline(LARGE, status="todo", priority="high")
    print(f"Експортовано todo + high: {export_jsonl(urgent, OUTPUT)}")


def demo_iterators() -> None:
    print("\nВласний iterator:", *StatusPath())
    print("Нескінченний генератор + islice:", *islice(task_codes(), 3))
    plan = ["Реліз", ["Тести", ["Unit", "Integration"]], "README"]
    print("Рекурсивний yield from:", *flatten_subtasks(plan))


def main() -> None:
    demo_sample()
    demo_large()
    demo_iterators()


if __name__ == "__main__":
    main()
