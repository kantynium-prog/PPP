"""Демонстрація: базові можливості, синхронізація та кеш."""

from time import perf_counter

from task_manager.analytics import (
    assignee_statistics,
    count_by_status,
    filter_tasks,
    find_overdue,
    hour_statistics,
    open_workloads,
    risks_bisect,
    sort_tasks,
)
from task_manager.cache import DashboardCache
from task_manager.data import TODAY, generate_tasks
from task_manager.models import TaskStore
from task_manager.parallel import run_counter


def timed_get(cache: DashboardCache, label: str) -> None:
    start = perf_counter()
    board = cache.get(TODAY)
    elapsed = (perf_counter() - start) * 1_000
    print(f"  {label:<24}{elapsed:9.4f} мс  {board.done=}, {board.overdue=}")


def main() -> None:
    tasks = generate_tasks(200_000)
    stats = hour_statistics([task.hours for task in tasks])
    urgent = sort_tasks(filter_tasks(tasks, status="todo", priority="high"))
    total, done, hours = assignee_statistics(tasks)["Виконавець 7"]
    risks = risks_bisect(open_workloads(tasks, TODAY))
    print(f"Завдань: {stats.count}, за статусом: {count_by_status(tasks)}")
    print(f"Невиконані з високим пріоритетом: {len(urgent)}")
    print(f"  найближчий термін: {urgent[0].title}, {urgent[0].deadline}")
    print(f"Прострочено: {len(find_overdue(tasks, TODAY))}")
    print(f"Виконавець 7: {total} завдань, виконано {done}, залишилось {hours} год")
    print(f"Середня оцінка: {stats.average:.2f} год (σ = {stats.std:.2f})")
    print(f"Ризик запізнення понад 50%: {sum(r > 0.5 for r in risks)} завдань")

    print("\nRace condition, очікується 16000 виконаних завдань:")
    print(f"  без Lock: {run_counter(safe=False)}")
    print(f"  з Lock:   {run_counter(safe=True)}")

    print("\nКеш dashboard:")
    store = TaskStore(tasks)
    cache = DashboardCache(store)
    timed_get(cache, "cold (miss)")
    timed_get(cache, "warm (hit)")
    store.update(urgent[0].task_id, status="done")
    timed_get(cache, "після зміни (miss)")
    timed_get(cache, "warm (hit)")
    print(f"  {cache.info()}")


if __name__ == "__main__":
    main()
