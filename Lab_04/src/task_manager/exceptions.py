"""Ієрархія винятків предметної області."""


class TaskError(Exception):
    """Базовий виняток системи завдань."""


class InvalidValueError(TaskError, ValueError):
    """Об'єкт отримав недопустиме значення."""


class PolicyViolationError(TaskError):
    """Правило роботи із завданнями забороняє цю дію."""


class DuplicateItemError(TaskError):
    """Об'єкт із таким ідентифікатором уже існує."""


class ItemNotFoundError(TaskError):
    """Об'єкт не знайдено."""
