"""Функція з навмисною помилкою для експериментів 1 і 2."""


def completion_percent(done: int, left: int) -> float:
    return done / (done + left + 1) * 100  # помилка: зайва одиниця
