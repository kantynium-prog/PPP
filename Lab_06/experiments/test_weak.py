"""Тест без assertion проходить попри помилку і дає 100% coverage."""

from experiments.buggy import completion_percent


def test_percent_weak() -> None:
    completion_percent(1, 3)
