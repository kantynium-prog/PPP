import pytest

from task_manager.analytics import (
    average_hours,
    build_summary,
    count_completed,
    count_priorities,
    find_longest,
    hours_by_status,
)
from task_manager.benchmark import run_benchmark
from task_manager.data import TASKS, generate_tasks
from task_manager.decorators import HISTORY, log_operation
from task_manager.processors import (
    create_hours_filter,
    create_id_index,
    create_priority_filter,
    filter_tasks,
    find_by_title,
    find_linear,
    get_unique_assignees,
    group_by_assignee_and_priority,
    group_by_status,
    run_pipeline,
    sort_tasks,
)


def test_index_matches_linear_search() -> None:
    index = create_id_index(TASKS)
    for task in TASKS:
        assert index[task["id"]] is find_linear(TASKS, task["id"])
    assert find_linear(TASKS, "немає") is None


def test_search_and_unique_assignees() -> None:
    assert [task["id"] for task in find_by_title(TASKS, "ТЕСТ")] == ["T-004"]
    assert len(get_unique_assignees(TASKS)) == 3


def test_closures_are_independent() -> None:
    high, low = create_priority_filter("high"), create_priority_filter("low")
    assert len(filter_tasks(TASKS, high)) == 4
    assert len(filter_tasks(TASKS, low)) == len(TASKS)


def test_filter_combines_args_and_kwargs() -> None:
    found = filter_tasks(TASKS, create_hours_filter(5, 10), status="todo")
    assert [task["id"] for task in found] == ["T-006", "T-008"]


def test_sort_and_pipeline() -> None:
    assert sort_tasks(TASKS, "hours", reverse=True)[0]["hours"] == 10
    result = run_pipeline(TASKS, lambda t: sort_tasks(t, "hours"), lambda t: t[:2])
    assert [task["hours"] for task in result] == [2, 3]


def test_grouping() -> None:
    assert len(group_by_status(TASKS)["in_progress"]) == 2
    assert group_by_assignee_and_priority(TASKS)["Марія Бойко"] == {
        "high": ["Написати тести"],
        "medium": ["Налаштувати CI"],
    }


def test_analytics() -> None:
    assert average_hours(*TASKS) == pytest.approx(5.25)
    assert average_hours() == 0.0
    assert count_completed(TASKS) == (2, 6)
    assert count_priorities(TASKS)["high"] == 4
    assert hours_by_status(TASKS) == {"done": 10, "in_progress": 11, "todo": 21}
    assert find_longest([]) is None
    summary = build_summary(TASKS, source="test")
    assert (summary["longest"], summary["source"]) == ("Підготувати реліз", "test")


def test_decorator_keeps_metadata_and_history() -> None:
    @log_operation("перевірка")
    def sample() -> int:
        """Документація."""
        return 1

    assert sample() == 1
    assert (sample.__name__, sample.__doc__) == ("sample", "Документація.")
    assert HISTORY[-1] == "перевірка (sample)"
    for _ in range(10):
        sample()
    assert len(HISTORY) == 5


def test_generated_data_is_reproducible() -> None:
    assert generate_tasks(20) == generate_tasks(20)
    assert [row[0] for row in run_benchmark((10,))] == [10]
