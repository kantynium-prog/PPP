"""Перетворення сирого запису на Task із перевіркою всіх полів."""

from collections.abc import Mapping
from typing import Any

from task_manager.exceptions import RecordValidationError
from task_manager.models import ProcessingConfig, Task


def parse_task(
    row: Mapping[str, Any], *, record_number: int, rules: ProcessingConfig
) -> Task:
    def fail(message: str, field: str) -> RecordValidationError:
        return RecordValidationError(message, record_number=record_number, field=field)

    def text(field: str) -> str:
        value = row.get(field)
        return "" if value is None else str(value).strip()

    def choice(field: str, allowed: tuple[str, ...]) -> str:
        value = text(field).lower()
        if value not in allowed:
            raise fail(f"Недопустиме значення {field}: {value!r}", field)
        return value

    if not isinstance(row, Mapping):
        raise fail("Запис має бути об'єктом", "record")
    raw_id = text("task_id")
    try:
        task_id = int(raw_id)
    except ValueError as error:
        raise fail(f"task_id не є цілим числом: {raw_id!r}", "task_id") from error
    if task_id <= 0:
        raise fail(f"task_id має бути додатним: {task_id}", "task_id")
    title = text("title")
    if not title:
        raise fail("Поле title порожнє", "title")
    return Task(
        task_id,
        title,
        text("description"),
        choice("priority", rules.allowed_priorities),
        choice("status", rules.allowed_statuses),
    )
