"""Перевірка даних, отриманих від користувача."""

from enum import StrEnum
from typing import TypeVar

from task_manager.config import MAX_DESCRIPTION_LENGTH, MAX_TITLE_LENGTH
from task_manager.exceptions import ValidationError
from task_manager.models import Priority, Status

E = TypeVar("E", bound=StrEnum)


def parse_title(value: str) -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValidationError("Назва не може бути порожньою")
    if len(cleaned) > MAX_TITLE_LENGTH:
        raise ValidationError(f"Назва довша за {MAX_TITLE_LENGTH} символів")
    return cleaned


def parse_description(value: str) -> str:
    cleaned = " ".join(value.split())
    if len(cleaned) > MAX_DESCRIPTION_LENGTH:
        raise ValidationError(f"Опис довший за {MAX_DESCRIPTION_LENGTH} символів")
    return cleaned


def parse_id(value: str) -> int:
    try:
        return int(value.strip())
    except ValueError as error:
        raise ValidationError("Номер завдання має бути цілим числом") from error


def _parse_choice(value: str, choices: type[E], field: str) -> E:
    try:
        return choices(value.strip().lower())
    except ValueError as error:
        allowed = ", ".join(choices)
        raise ValidationError(f"Невідомий {field}. Допустимо: {allowed}") from error


def parse_priority(value: str) -> Priority:
    return _parse_choice(value, Priority, "пріоритет")


def parse_status(value: str) -> Status:
    return _parse_choice(value, Status, "статус")
