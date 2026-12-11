import pytest

from task_manager.exceptions import (
    DuplicateTaskError,
    TaskNotFoundError,
    ValidationError,
)
from task_manager.main import create_demo_tasks
from task_manager.models import Priority, Status, Task
from task_manager.services import (
    change_status,
    count_completed,
    create_task,
    filter_tasks,
    search_tasks,
    sort_by_priority,
)
from task_manager.validators import (
    parse_description,
    parse_id,
    parse_priority,
    parse_status,
    parse_title,
)


@pytest.fixture
def tasks() -> list[Task]:
    return create_demo_tasks()


def test_create_task_assigns_next_id(tasks: list[Task]) -> None:
    task = create_task(tasks, "Зібрати пакет", "", Priority.LOW)
    assert (task.id, task.status) == (7, Status.TODO)
    assert tasks[-1] is task
    assert create_task([], "Перше", "", Priority.LOW).id == 1


def test_duplicate_is_rejected_only_while_active(tasks: list[Task]) -> None:
    with pytest.raises(DuplicateTaskError):
        create_task(tasks, "додати тести", "", Priority.LOW)
    change_status(tasks, 5, Status.DONE)
    assert create_task(tasks, "Додати тести", "", Priority.LOW).id == 7


def test_change_status(tasks: list[Task]) -> None:
    assert change_status(tasks, 1, Status.IN_PROGRESS).status is Status.IN_PROGRESS
    with pytest.raises(TaskNotFoundError):
        change_status(tasks, 99, Status.DONE)


def test_filter_combines_criteria(tasks: list[Task]) -> None:
    found = filter_tasks(tasks, status=Status.TODO, priority=Priority.HIGH)
    assert [task.id for task in found] == [1, 5]
    assert len(filter_tasks(tasks, status=Status.DONE)) == 2
    assert filter_tasks(tasks) == tasks


def test_search_checks_title_and_description(tasks: list[Task]) -> None:
    assert [task.id for task in search_tasks(tasks, " GIT ")] == [2]
    assert [task.id for task in search_tasks(tasks, "валідація")] == [5]


def test_count_completed(tasks: list[Task]) -> None:
    assert count_completed(tasks) == (2, 4)
    assert count_completed([]) == (0, 0)


def test_sort_puts_important_tasks_first(tasks: list[Task]) -> None:
    assert [task.id for task in sort_by_priority(tasks)] == [1, 4, 5, 2, 3, 6]


def test_validators() -> None:
    assert parse_title("  Написати   звіт ") == "Написати звіт"
    assert parse_description("") == ""
    assert parse_priority(" HIGH ") is Priority.HIGH
    for parser, value in (
        (parse_title, "  "),
        (parse_title, "x" * 121),
        (parse_description, "x" * 501),
        (parse_id, "перше"),
        (parse_priority, "urgent"),
        (parse_status, "closed"),
    ):
        with pytest.raises(ValidationError):
            parser(value)
