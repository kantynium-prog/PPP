"""Експерименти з design: створення залежностей та inheritance/composition."""

from collections.abc import Callable

from task_manager.adapters import ConsoleNotifier
from task_manager.protocols import Notifier


class TightlyCoupledService:
    """Варіант A: сервіс сам створює конкретну залежність."""

    def __init__(self) -> None:
        self._notifier = ConsoleNotifier()

    def add(self, title: str) -> None:
        self._notifier.notify(f"Додано {title}")


class InjectedService:
    """Варіант B: залежність передано ззовні, відома лише абстракція."""

    def __init__(self, notifier: Notifier) -> None:
        self._notifier = notifier

    def add(self, title: str) -> None:
        self._notifier.notify(f"Додано {title}")


class BaseProcessor:
    """Inheritance: кроки зафіксовано в базовому класі."""

    def process(self, line: str) -> str:
        return self.format(self.parse(line))

    def parse(self, line: str) -> list[str]:
        raise NotImplementedError

    def format(self, fields: list[str]) -> str:
        return " | ".join(fields)


class CsvProcessor(BaseProcessor):
    def parse(self, line: str) -> list[str]:
        return line.split(",")


class ComposedProcessor:
    """Composition: parser і formatter — незалежні замінні частини."""

    def __init__(
        self,
        parser: Callable[[str], list[str]],
        formatter: Callable[[list[str]], str],
    ) -> None:
        self._parser = parser
        self._formatter = formatter

    def process(self, line: str) -> str:
        return self._formatter(self._parser(line))
