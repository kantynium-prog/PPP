"""Налаштування застосунку зі змінних середовища."""

import os
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ClientSettings:
    """Параметри асинхронного HTTP-клієнта."""

    base_url: str = field(
        default_factory=lambda: os.getenv(
            "TASK_MANAGER_API_URL", "http://127.0.0.1:8000"
        )
    )
    request_timeout: float = 5.0
    total_timeout: float = 15.0
    attempts: int = 3
    backoff: float = 0.2
    concurrency: int = 3
