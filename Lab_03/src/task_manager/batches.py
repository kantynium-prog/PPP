"""Пакетна обробка потоку."""

from collections.abc import Iterable, Iterator
from itertools import islice
from typing import TypeVar

T = TypeVar("T")


def batched(items: Iterable[T], size: int) -> Iterator[list[T]]:
    if size <= 0:
        raise ValueError("Розмір пакета має бути додатним")
    iterator = iter(items)
    while batch := list(islice(iterator, size)):
        yield batch
