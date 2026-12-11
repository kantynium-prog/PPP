"""Конкретні реалізації Exporter і Notifier (без успадкування Protocol)."""

import json
from collections.abc import Iterable

from task_manager.dto import task_to_payload
from task_manager.models import Task


class JsonExporter:
    def export(self, tasks: Iterable[Task]) -> str:
        payload = [task_to_payload(task) for task in tasks]
        return json.dumps(payload, ensure_ascii=False, indent=2)


class TextExporter:
    def export(self, tasks: Iterable[Task]) -> str:
        return "\n".join(f"- {task}" for task in tasks)


class ConsoleNotifier:
    def notify(self, message: str) -> None:
        print(f"[сповіщення] {message}")


class MemoryNotifier:
    """Fake для тестів: запам'ятовує повідомлення."""

    def __init__(self) -> None:
        self.messages: list[str] = []

    def notify(self, message: str) -> None:
        self.messages.append(message)
