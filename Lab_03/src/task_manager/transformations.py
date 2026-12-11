"""Стадії перетворення записів."""

from collections.abc import Iterable, Iterator

from task_manager.models import TaskRecord

MARKS = {"todo": "[ ]", "in_progress": "[~]", "done": "[x]"}


def normalize_titles(tasks: Iterable[TaskRecord]) -> Iterator[TaskRecord]:
    """Прибирає зайві пробіли всередині назви."""
    for task in tasks:
        yield task._replace(title=" ".join(task.title.split()))


def to_short(tasks: Iterable[TaskRecord], width: int = 30) -> Iterator[str]:
    """Лінивий короткий вигляд: позначка, номер, назва, пріоритет, опис."""
    for task in tasks:
        text = task.description
        if len(text) > width:
            text = text[: width - 1].rstrip() + "…"
        mark = MARKS[task.status]
        yield f"{mark} #{task.task_id} {task.title} ({task.priority}): {text}"
