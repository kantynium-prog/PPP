from collections.abc import Iterator
from itertools import islice
from pathlib import Path

import pytest

from task_manager.analytics import (
    calculate_statistics,
    count_by,
    id_gaps,
    running_completion,
)
from task_manager.batches import batched
from task_manager.experiments import eager_completed, lazy_completed
from task_manager.filters import (
    filter_tasks,
    find_by_id,
    search_by_title,
    validate_tasks,
)
from task_manager.generator import generate_tasks
from task_manager.iterators import StatusPath, flatten_subtasks, task_codes
from task_manager.models import StreamStats, TaskRecord
from task_manager.pipeline import build_pipeline, export_jsonl, first_incomplete
from task_manager.transformations import to_short

TASKS = [
    TaskRecord(1, "Написати код", "Модель", "high", "done"),
    TaskRecord(2, "Написати тести", "Сервіси", "high", "todo"),
    TaskRecord(5, "Оформити звіт", "Дуже довгий опис завдання", "low", "todo"),
]


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "tasks.csv"
    generate_tasks(path, 1_000, invalid_every=100)
    return path


def test_custom_iterator_is_one_shot() -> None:
    path = StatusPath("in_progress")
    assert iter(path) is path
    assert list(path) == ["in_progress", "done"]
    assert list(path) == []


def test_infinite_and_recursive_generators() -> None:
    assert list(islice(task_codes("A"), 2)) == ["A-0001", "A-0002"]
    assert list(flatten_subtasks(["а", ["б", ["в"]]])) == ["а", "б", "в"]


def test_invalid_records_are_counted(source: Path) -> None:
    stats = StreamStats()
    assert sum(1 for _ in build_pipeline(source, stats=stats)) == 990
    assert (stats.valid, stats.invalid) == (990, 10)


@pytest.mark.parametrize(
    "changes",
    [
        {"task_id": "0"},
        {"task_id": "x"},
        {"title": " "},
        {"priority": "urgent"},
        {"status": ""},
    ],
)
def test_each_rule_rejects_record(changes: dict[str, str]) -> None:
    row = {key: str(value) for key, value in TASKS[0]._asdict().items()}
    assert len(list(validate_tasks([row]))) == 1
    assert list(validate_tasks([row | changes])) == []


def test_missing_column_is_invalid() -> None:
    stats = StreamStats()
    assert list(validate_tasks([{"task_id": "1"}], stats)) == []
    assert stats.invalid == 1


def test_filter_by_status_and_priority() -> None:
    assert [t.task_id for t in filter_tasks(TASKS, status="todo")] == [2, 5]
    both = filter_tasks(TASKS, status="todo", priority="high")
    assert [t.task_id for t in both] == [2]


def test_lazy_search_stops_early() -> None:
    consumed = []

    def tasks() -> Iterator[TaskRecord]:
        for task in TASKS:
            consumed.append(task.task_id)
            yield task

    assert find_by_id(tasks(), 2) == TASKS[1]
    assert consumed == [1, 2]
    assert find_by_id(TASKS, 99) is None
    assert [t.task_id for t in search_by_title(TASKS, "НАПИСАТИ")] == [1, 2]


def test_first_incomplete(source: Path) -> None:
    found = first_incomplete(source, 5)
    assert len(found) == 5
    assert all(task.status != "done" for task in found)


def test_statistics() -> None:
    stats = calculate_statistics(TASKS)
    assert (stats.completed, stats.incomplete) == (1, 2)
    assert stats.completion_rate == pytest.approx(100 / 3)
    assert stats.priorities["high"] == 2
    assert calculate_statistics([]).completion_rate == 0.0
    assert list(running_completion(TASKS)) == pytest.approx([100, 50, 100 / 3])
    assert list(id_gaps(TASKS)) == [(2, 5)]


def test_groupby_after_sorting() -> None:
    mixed = [TASKS[1], TASKS[0], TASKS[2]]
    assert list(count_by(mixed, "status")) == [("done", 1), ("todo", 2)]
    assert list(count_by(mixed, "priority")) == [("high", 2), ("low", 1)]


def test_batches() -> None:
    assert [len(batch) for batch in batched(range(10), 4)] == [4, 4, 2]
    with pytest.raises(ValueError):
        next(batched([1], 0))


def test_short_representation_is_lazy() -> None:
    lines = to_short(iter(TASKS), width=10)
    assert next(lines) == "[x] #1 Написати код (high): Модель"
    assert list(lines)[-1] == "[ ] #5 Оформити звіт (low): Дуже довг…"


def test_pipeline_joins_files_and_exports(source: Path, tmp_path: Path) -> None:
    output = tmp_path / "out" / "tasks.jsonl"
    assert export_jsonl(build_pipeline(source, source), output) == 1_980
    assert len(output.read_text(encoding="utf-8").splitlines()) == 1_980


def test_pipeline_normalizes_title(tmp_path: Path) -> None:
    path = tmp_path / "one.csv"
    path.write_text(
        "task_id,title,description,priority,status\n1, Два   слова ,,LOW,Todo\n",
        encoding="utf-8",
    )
    assert next(build_pipeline(path)) == TaskRecord(1, "Два слова", "", "low", "todo")


def test_eager_and_lazy_agree(source: Path) -> None:
    assert eager_completed(source) == lazy_completed(source)
