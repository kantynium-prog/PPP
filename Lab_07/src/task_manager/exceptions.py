"""Винятки системи керування завданнями."""


class TaskManagerError(Exception):
    """Базовий виняток."""


class NotFoundError(TaskManagerError):
    """Запис із таким id не знайдено."""


class ConstraintError(TaskManagerError):
    """База даних відхилила зміни через порушення обмеження."""


class TransitionError(TaskManagerError):
    """Такий перехід між статусами заборонено."""
