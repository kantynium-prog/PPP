"""Демонстрація обробки списку завдань."""

import json

from task_manager.analytics import build_summary, count_completed, hours_by_status
from task_manager.data import FIELDS, TASKS, TaskRecord
from task_manager.decorators import HISTORY, measure_time
from task_manager.processors import (
    create_hours_filter,
    create_id_index,
    create_priority_filter,
    filter_tasks,
    find_by_title,
    get_unique_assignees,
    group_by_assignee_and_priority,
    group_by_status,
    run_pipeline,
    sort_tasks,
)


def print_tasks(title: str, tasks: list[TaskRecord]) -> None:
    print(f"\n{title}:")
    for task in tasks:
        print(
            f"  {task['id']}  {task['title']:<20}{task['assignee']:<15}"
            f"{task['priority']:<8}{task['status']:<12}{task['hours']:>3} год"
        )


@measure_time
def process_tasks(tasks: list[TaskRecord]) -> dict[str, object]:
    return build_summary(tasks, source="demo", fields=len(FIELDS))


def main() -> None:
    print_tasks("Завдання за виконавцем", sort_tasks(TASKS, "assignee", "id"))
    print("\nВиконавці (set):", ", ".join(sorted(get_unique_assignees(TASKS))))
    print("Пошук T-004 (dict):", create_id_index(TASKS)["T-004"]["title"])
    print_tasks("Пошук за назвою «тест»", find_by_title(TASKS, "тест"))

    is_important = create_priority_filter("medium")
    waiting = filter_tasks(TASKS, is_important, status="todo")
    print_tasks("Очікують, пріоритет від medium", waiting)

    print("\nКількість завдань за статусом:")
    for status, items in group_by_status(TASKS).items():
        print(f"  {status:<14}{len(items)}")
    print("Годин за статусом:")
    for status, hours in hours_by_status(TASKS).items():
        print(f"  {status:<14}{hours}")
    print("Виконавець → пріоритет:")
    for assignee, groups in group_by_assignee_and_priority(TASKS).items():
        print(f"  {assignee}: {groups}")
    print("Виконано і не виконано (tuple):", count_completed(TASKS))

    short = run_pipeline(
        TASKS,
        lambda tasks: filter_tasks(tasks, create_hours_filter(1, 5), is_important),
        lambda tasks: sort_tasks(tasks, "hours", reverse=True),
    )
    print_tasks("Pipeline: до 5 годин, від medium, за спаданням", short)

    print("\nПідсумок:")
    print(json.dumps(process_tasks(TASKS), ensure_ascii=False, indent=2))
    print("\nОстанні операції (deque):", *HISTORY, sep="\n  ")


if __name__ == "__main__":
    main()
