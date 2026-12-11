from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

from benchmarks.framework import Benchmark, save_csv
from task_manager.analytics import (
    assignee_statistics,
    count_by_status,
    delay_risk,
    filter_tasks,
    find_overdue,
    hour_statistics,
    open_workloads,
    risks_bisect,
    risks_sequential,
    sort_tasks,
)
from task_manager.cache import DashboardCache
from task_manager.data import (
    TODAY,
    generate_tasks,
    read_sequential,
    read_threads,
    write_parts,
)
from task_manager.models import Task, TaskStore
from task_manager.parallel import risks_processes, risks_threads, run_counter
from task_manager.profiling import peak_memory, profile
from task_manager.vectorized import hour_statistics_numpy, risks_numpy


def day(offset: int) -> date:
    return TODAY + timedelta(days=offset)


TASKS = [
    Task(1, "А", "low", "todo", "Олена", 10, day(-1)),
    Task(2, "Б", "high", "done", "Ігор", 20, day(-5)),
    Task(3, "В", "high", "in_progress", "Олена", 30, day(3)),
    Task(4, "Г", "high", "todo", "Ігор", 5, day(0)),
]
WORKLOADS = [(10, 0), (30, 12), (5, 5), (8, 40), (1, 240)]


def ids(tasks: list[Task]) -> list[int]:
    return [task.task_id for task in tasks]


def test_basic_features() -> None:
    assert ids(filter_tasks(TASKS, status="todo")) == [1, 4]
    assert ids(filter_tasks(TASKS, status="todo", priority="high")) == [4]
    assert ids(sort_tasks(TASKS)) == [2, 4, 3, 1]
    assert count_by_status(TASKS) == {"todo": 2, "in_progress": 1, "done": 1}
    assert assignee_statistics(TASKS) == {"Олена": (2, 0, 40), "Ігор": (2, 1, 5)}


def test_overdue_ignores_done_and_today() -> None:
    assert ids(find_overdue(TASKS, TODAY)) == [1]


def test_dataset_is_reproducible() -> None:
    assert generate_tasks(100) == generate_tasks(100)


def test_numpy_statistics_match_python() -> None:
    hours = [task.hours for task in generate_tasks(5_000)]
    expected, actual = hour_statistics(hours), hour_statistics_numpy(hours)
    assert (actual.count, actual.minimum, actual.maximum) == (
        expected.count,
        expected.minimum,
        expected.maximum,
    )
    assert actual.average == pytest.approx(expected.average)
    assert actual.std == pytest.approx(expected.std)


@pytest.mark.parametrize("function", [hour_statistics, hour_statistics_numpy])
def test_empty_statistics(function: object) -> None:
    with pytest.raises(ValueError, match="немає"):
        function([])  # type: ignore[operator]


def test_workloads_skip_completed_tasks() -> None:
    assert open_workloads(TASKS, TODAY) == [(10, 0), (30, 12), (5, 0)]


def test_risk_depends_on_deadline() -> None:
    assert delay_risk((10, 0)) == 1.0
    assert delay_risk((1, 240)) == 0.0
    assert delay_risk((10, 20)) < delay_risk((10, 10)) < delay_risk((10, 5))


def test_all_risk_versions_agree() -> None:
    expected = risks_sequential(WORKLOADS)
    assert risks_threads(WORKLOADS, 2) == expected
    assert risks_processes(WORKLOADS, 2) == expected
    assert risks_bisect(WORKLOADS) == expected
    assert np.array_equal(risks_numpy(WORKLOADS), expected)


def test_parallel_file_reading(tmp_path: Path) -> None:
    paths = write_parts(generate_tasks(100), tmp_path, 4)
    sequential = read_sequential(paths)
    assert sorted(ids(sequential)) == list(range(1, 101))
    assert read_threads(paths) == sequential


def test_lock_prevents_lost_updates() -> None:
    assert run_counter(safe=True, threads=4, tasks=200) == 800


def test_store_rejects_duplicates() -> None:
    store = TaskStore(TASKS)
    with pytest.raises(ValueError, match="вже існує"):
        store.add(TASKS[0])
    assert store.version == 0


def test_cache_is_invalidated_by_every_change() -> None:
    store = TaskStore(TASKS)
    cache = DashboardCache(store)
    first = cache.get(TODAY)
    assert (first.todo, first.done, first.overdue, first.busiest) == (2, 1, 1, "Олена")
    assert cache.get(TODAY) is first
    assert cache.info() == "hits=1, misses=1, currsize=1"

    store.add(Task(5, "Д", "low", "todo", "Ігор", 1, day(1)))
    assert cache.get(TODAY).todo == 3
    store.update(1, status="done")
    assert cache.get(TODAY).overdue == 0
    store.update(3, assignee="Ігор")
    assert cache.get(TODAY).busiest == "Ігор"
    store.update(3, priority="low")
    cache.get(TODAY)
    assert cache.info() == "hits=1, misses=5, currsize=5"


def test_cache_depends_on_date() -> None:
    cache = DashboardCache(TaskStore(TASKS))
    assert (cache.get(TODAY).overdue, cache.get(day(1)).overdue) == (1, 2)
    cache.clear()
    assert cache.info() == "hits=0, misses=0, currsize=0"


def test_profiling_tools() -> None:
    assert "risks_sequential" in profile(lambda: risks_sequential(WORKLOADS))
    assert peak_memory(lambda: [0] * 1_000_000) > 1


def test_benchmark_framework(tmp_path: Path) -> None:
    bench = Benchmark("demo", 1, same=lambda a, b: a == b, repeats=5)
    bench.add("baseline", lambda: 1)
    save_csv(bench.run(), tmp_path / "out.csv")
    assert "baseline" in (tmp_path / "out.csv").read_text(encoding="utf-8")
    bench.add("broken", lambda: 2)
    with pytest.raises(AssertionError, match="broken"):
        bench.run()


def test_benchmark_alternates_methods() -> None:
    calls: list[str] = []
    bench = Benchmark("demo", 1, same=lambda a, b: True, repeats=2, memory=False)
    bench.add("first", lambda: calls.append("first"))
    bench.add("second", lambda: calls.append("second"))
    bench.run()
    assert calls == ["first", "second", "first", "second"]
