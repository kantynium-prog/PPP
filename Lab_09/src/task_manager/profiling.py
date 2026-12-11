"""Профілювання: cProfile для часу, tracemalloc для пам'яті."""

import cProfile
import io
import pstats
import tracemalloc
from collections.abc import Callable

from task_manager.analytics import (
    assignee_statistics,
    count_by_status,
    filter_tasks,
    find_overdue,
    hour_statistics,
    open_workloads,
    risks_bisect,
    risks_sequential,
    sort_tasks,
)
from task_manager.data import TODAY, generate_tasks
from task_manager.models import Task
from task_manager.vectorized import hour_statistics_numpy, risks_numpy, to_array


def common_operations(tasks: list[Task]) -> None:
    filter_tasks(tasks, status="todo", priority="high")
    sort_tasks(tasks)
    count_by_status(tasks)
    find_overdue(tasks, TODAY)
    assignee_statistics(tasks)


def task_report(tasks: list[Task]) -> None:
    """Усі операції із завданнями; ризик — для перших 10 000 невиконаних."""
    common_operations(tasks)
    hour_statistics([task.hours for task in tasks])
    risks_sequential(open_workloads(tasks, TODAY)[:10_000])


def optimized_report(tasks: list[Task]) -> None:
    common_operations(tasks)
    hour_statistics_numpy([task.hours for task in tasks])
    risks_numpy(open_workloads(tasks, TODAY)[:10_000])


def profile(function: Callable[[], object], lines: int = 12) -> str:
    profiler = cProfile.Profile()
    profiler.runcall(function)
    stream = io.StringIO()
    stats = pstats.Stats(profiler, stream=stream).strip_dirs()
    stats.sort_stats("cumulative").print_stats(lines)
    return stream.getvalue().strip()


def peak_memory(function: Callable[[], object]) -> float:
    tracemalloc.start()
    try:
        function()
        return tracemalloc.get_traced_memory()[1] / 1024 / 1024
    finally:
        tracemalloc.stop()


def main() -> None:
    size = 200_000
    tasks = generate_tasks(size)
    hours = [task.hours for task in tasks]
    workloads = open_workloads(tasks, TODAY)
    array = to_array(workloads)
    print(f"До оптимізації, {size} завдань\n{profile(lambda: task_report(tasks))}")
    print(f"\nПісля оптимізації\n{profile(lambda: optimized_report(tasks), 12)}")

    print("\nПікова пам'ять (tracemalloc), МБ")
    rows: dict[str, Callable[[], object]] = {
        "створення завдань": lambda: generate_tasks(size),
        "сортування": lambda: sort_tasks(tasks),
        "статистика виконавців": lambda: assignee_statistics(tasks),
        "статистика годин, Python": lambda: hour_statistics(hours),
        "перетворення list → int32 array": lambda: to_array(hours),
        "ризики, Python + bisect": lambda: risks_bisect(workloads),
        "ризики, NumPy": lambda: risks_numpy(array),
    }
    for name, function in rows.items():
        print(f"  {name:<34}{peak_memory(function):8.2f}")


if __name__ == "__main__":
    main()
