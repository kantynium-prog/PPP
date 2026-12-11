"""Узагальнене сховище в пам'яті."""

from collections.abc import Iterator
from typing import Generic, TypeVar

from task_manager.exceptions import DuplicateItemError, ItemNotFoundError
from task_manager.protocols import HasId

T = TypeVar("T", bound=HasId)


class InMemoryRepository(Generic[T]):
    def __init__(self) -> None:
        self._items: dict[int, T] = {}

    def add(self, item: T) -> None:
        if item.id in self._items:
            raise DuplicateItemError(f"Об'єкт з id={item.id} вже існує")
        self._items[item.id] = item

    def get(self, item_id: int) -> T:
        try:
            return self._items[item_id]
        except KeyError as error:
            raise ItemNotFoundError(f"Об'єкт з id={item_id} не знайдено") from error

    def all(self) -> list[T]:
        return list(self._items.values())

    def remove(self, item_id: int) -> T:
        item = self.get(item_id)
        del self._items[item_id]
        return item

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[T]:
        return iter(self._items.values())
