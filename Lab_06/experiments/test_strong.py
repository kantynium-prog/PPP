"""Тест зі змістовною перевіркою виявляє помилку."""

import pytest

from experiments.buggy import completion_percent


def test_percent_strong() -> None:
    assert completion_percent(1, 3) == pytest.approx(25)
