"""Статуси, фільтри, підрахунок і взаємодія із залежностями."""

import logging
from pathlib import Path
from unittest.mock import Mock, call, create_autospec

import pytest

from task_manager.board import ConsoleNotifier, TaskBoard, classify_progress
from task_manager.exceptions import (
    DataExportError,
    DuplicateTaskError,
    NotificationError,
    StatusTransitionError,
    TaskNotFoundError,
)
from task_manager.exporters import JsonExporter
from task_manager.models import Task
from task_manager.repository import InMemoryTaskRepository
from tests.conftest import TaskFactory


@pytest.fixture
def notifier() -> Mock:
    mock: Mock = create_autospec(ConsoleNotifier, instance=True)
    return mock


@pytest.fixture
def exporter() -> Mock:
    mock: Mock = create_autospec(JsonExporter, instance=True)
    mock.export.return_value = 2
    return mock


@pytest.fixture
def board(
    repository: InMemoryTaskRepository, notifier: Mock, exporter: Mock
) -> TaskBoard:
    return TaskBoard(repository, notifier, exporter)


def test_new_task_is_saved_and_announced(
    board: TaskBoard, repository: InMemoryTaskRepository, notifier: Mock
) -> None:
    task = Task(10, "Нове", "", "low", "todo")
    board.add(task)
    assert repository.get(10) == task
    notifier.notify.assert_called_once_with("Створено «Нове»")


def test_duplicate_does_not_change_state(
    board: TaskBoard,
    repository: InMemoryTaskRepository,
    notifier: Mock,
    tasks: list[Task],
) -> None:
    with pytest.raises(DuplicateTaskError):
        board.add(tasks[0])
    assert len(repository.all()) == 4
    notifier.notify.assert_not_called()


@pytest.mark.parametrize(
    ("task_id", "status"),
    [(3, "in_progress"), (2, "done"), (2, "todo"), (1, "in_progress")],
    ids=["start", "finish", "return", "reopen"],
)
def test_allowed_transitions(board: TaskBoard, task_id: int, status: str) -> None:
    assert board.change_status(task_id, status).status == status


@pytest.mark.parametrize(
    ("task_id", "status"),
    [(3, "done"), (1, "todo"), (3, "todo"), (3, "closed")],
    ids=["skip-step", "done-to-todo", "same", "unknown"],
)
def test_invalid_transition_keeps_status(
    board: TaskBoard,
    repository: InMemoryTaskRepository,
    notifier: Mock,
    task_id: int,
    status: str,
) -> None:
    before = repository.get(task_id)
    with pytest.raises(StatusTransitionError, match="заборонено"):
        board.change_status(task_id, status)
    assert repository.get(task_id) == before
    notifier.notify.assert_not_called()


def test_unknown_task(board: TaskBoard) -> None:
    with pytest.raises(TaskNotFoundError) as info:
        board.change_status(99, "done")
    assert isinstance(info.value.__cause__, KeyError)


def test_notifications_follow_changes(board: TaskBoard, notifier: Mock) -> None:
    board.change_status(3, "in_progress")
    board.change_status(3, "done")
    assert notifier.notify.call_args_list == [
        call("«Оформити README»: todo → in_progress"),
        call("«Оформити README»: in_progress → done"),
    ]


def test_notifier_failure_keeps_change(
    board: TaskBoard,
    repository: InMemoryTaskRepository,
    notifier: Mock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    notifier.notify.side_effect = NotificationError("сервер недоступний")
    with caplog.at_level(logging.WARNING):
        board.change_status(2, "done")
    assert repository.get(2).status == "done"
    assert "Сповіщення не надіслано" in caplog.text


@pytest.mark.parametrize(("priority", "expected"), [("high", 3), ("medium", 0)])
def test_filter_by_priority(board: TaskBoard, priority: str, expected: int) -> None:
    assert len(board.filter(priority=priority)) == expected


@pytest.mark.parametrize(
    ("status", "ids"), [("todo", [3, 4]), ("in_progress", [2]), ("done", [1])]
)
def test_filter_by_status(board: TaskBoard, status: str, ids: list[int]) -> None:
    assert [task.task_id for task in board.filter(status=status)] == ids


def test_filters_are_combined(board: TaskBoard) -> None:
    assert [t.task_id for t in board.filter(status="todo", priority="high")] == [4]


def test_find_checks_title_and_description(board: TaskBoard) -> None:
    assert [task.task_id for task in board.find(" МОДЕЛЬ ")] == [1, 2]
    assert board.find("немає такого") == []


def test_counts(board: TaskBoard) -> None:
    assert board.count_completed() == (1, 3)
    assert board.completion_percent() == pytest.approx(25.0)


def test_empty_board(notifier: Mock, exporter: Mock) -> None:
    board = TaskBoard(InMemoryTaskRepository(), notifier, exporter)
    assert board.count_completed() == (0, 0)
    assert board.completion_percent() == 0.0
    assert board.filter() == []


def test_board_reads_mock_repository(
    task_factory: TaskFactory, notifier: Mock, exporter: Mock
) -> None:
    repository = create_autospec(InMemoryTaskRepository, instance=True)
    repository.get.return_value = task_factory(status="in_progress")
    updated = TaskBoard(repository, notifier, exporter).change_status(1, "done")
    repository.get.assert_called_once_with(1)
    repository.update.assert_called_once_with(updated)


def test_repository_failure_stops_notification(
    task_factory: TaskFactory, notifier: Mock, exporter: Mock
) -> None:
    repository = create_autospec(InMemoryTaskRepository, instance=True)
    repository.add.side_effect = OSError("диск недоступний")
    with pytest.raises(OSError, match="диск"):
        TaskBoard(repository, notifier, exporter).add(task_factory())
    notifier.notify.assert_not_called()


def test_export_passes_only_selected_tasks(
    board: TaskBoard, exporter: Mock, tasks: list[Task]
) -> None:
    path = Path("report.json")
    assert board.export(path, status="todo") == 2
    exporter.export.assert_called_once_with(tasks[2:], path)


def test_export_failure_is_propagated(board: TaskBoard, exporter: Mock) -> None:
    exporter.export.side_effect = DataExportError("диск заповнено")
    with pytest.raises(DataExportError, match="диск"):
        board.export(Path("report.json"), status="todo")


def test_empty_result_is_not_exported(board: TaskBoard, exporter: Mock) -> None:
    assert board.export(Path("report.json"), status="closed") == 0
    exporter.export.assert_not_called()


@pytest.mark.parametrize(
    ("percent", "expected"),
    [
        (0, "початок роботи"),
        (49.9, "початок роботи"),
        (50, "більшість готова"),
        (99.9, "більшість готова"),
        (100, "завершено"),
    ],
)
def test_classify_progress_boundaries(percent: float, expected: str) -> None:
    assert classify_progress(percent) == expected
