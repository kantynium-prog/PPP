"""Декоратори: вимірювання часу та журнал останніх операцій."""

from collections import deque
from collections.abc import Callable
from functools import wraps
from time import perf_counter
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")

# deque з maxlen сама відкидає найстаріші операції
HISTORY: deque[str] = deque(maxlen=5)


def measure_time(func: Callable[P, R]) -> Callable[P, R]:
    """Виводить час виконання функції."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = perf_counter()
        result = func(*args, **kwargs)
        print(f"[time] {func.__name__}: {perf_counter() - start:.6f} s")
        return result

    return wrapper


def log_operation(label: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Параметризований декоратор: записує операцію в історію."""

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            result = func(*args, **kwargs)
            HISTORY.append(f"{label} ({func.__name__})")
            return result

        return wrapper

    return decorator
