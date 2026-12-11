"""Створення завдань і перевірка полів."""

from typing import Any

import pytest

from task_manager.exceptions import RecordValidationError
from task_manager.models import ProcessingConfig, Task
from task_manager.tasks import BugTask, FeatureTask, create_task
from task_manager.validators import parse_task


def raw_task(**changes: Any) -> dict[str, Any]:
    return {
        "task_id": "1",
        "title": "Написати тести",
        "description": "Сервіси",
        "priority": "high",
        "status": "todo",
    } | changes


def test_valid_record_becomes_task(rules: ProcessingConfig) -> None:
    row = raw_task(title="  Звіт ", priority="HIGH", description=None)
    task = parse_task(row, record_number=1, rules=rules)
    assert task == Task(1, "Звіт", "", "high", "todo")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", ""),
        ("title", "   "),
        ("title", None),
        ("task_id", 0),
        ("task_id", -1),
        ("task_id", "1.5"),
        ("task_id", None),
        ("priority", "urgent"),
        ("priority", ""),
        ("status", "closed"),
        ("status", None),
    ],
)
def test_invalid_value_is_rejected(
    rules: ProcessingConfig, field: str, value: object
) -> None:
    with pytest.raises(RecordValidationError) as info:
        parse_task(raw_task(**{field: value}), record_number=4, rules=rules)
    assert info.value.field == field
    assert info.value.record_number == 4


def test_missing_field_is_rejected(rules: ProcessingConfig) -> None:
    record = raw_task()
    del record["status"]
    with pytest.raises(RecordValidationError, match="status"):
        parse_task(record, record_number=1, rules=rules)


def test_original_error_is_chained(rules: ProcessingConfig) -> None:
    with pytest.raises(RecordValidationError) as info:
        parse_task(raw_task(task_id="abc"), record_number=1, rules=rules)
    assert isinstance(info.value.__cause__, ValueError)


@pytest.mark.parametrize("record", [1, "рядок", None, ["список"]])
def test_non_object_record_is_rejected(rules: ProcessingConfig, record: Any) -> None:
    with pytest.raises(RecordValidationError, match="об'єктом"):
        parse_task(record, record_number=1, rules=rules)


def test_create_each_kind_of_task(rules: ProcessingConfig) -> None:
    task = create_task(1, "Звіт", "low", rules=rules)
    bug = create_task(2, "Збій", "high", rules=rules, steps="натиснути «Зберегти»")
    feature = create_task(3, "Пошук", "medium", rules=rules, acceptance="є результат")
    assert (type(task), task.status) == (Task, "todo")
    assert isinstance(bug, BugTask) and bug.steps == "натиснути «Зберегти»"
    assert isinstance(feature, FeatureTask) and feature.acceptance == "є результат"
    assert bug.to_dict()["steps"] == bug.steps


def test_kind_details_are_validated(rules: ProcessingConfig) -> None:
    with pytest.raises(RecordValidationError) as info:
        create_task(1, "Збій", "high", rules=rules, steps=" ")
    assert info.value.field == "steps"
    with pytest.raises(ValueError, match="не може бути"):
        create_task(1, "Збій", "high", rules=rules, steps="а", acceptance="б")
