"""Власні винятки застосунку."""


class TaskManagerError(Exception):
    """Базовий виняток системи керування завданнями."""


class ValidationError(TaskManagerError):
    """Введені дані про завдання некоректні."""


class DuplicateTaskError(TaskManagerError):
    """Незавершене завдання з такою назвою вже існує."""


class TaskNotFoundError(TaskManagerError):
    """Завдання з таким номером немає."""
