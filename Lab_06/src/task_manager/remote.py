"""Асинхронне сховище завдань, доступне через мережу."""

import asyncio
from typing import Any, Protocol

from task_manager.exceptions import RemoteRepositoryError
from task_manager.models import ProcessingConfig, Task
from task_manager.validators import parse_task


class TaskClient(Protocol):
    async def fetch(self, task_id: int) -> dict[str, Any]: ...


class RemoteTaskRepository:
    """Повторює запит після мережевого збою; помилки даних не повторює."""

    def __init__(
        self, client: TaskClient, rules: ProcessingConfig, attempts: int = 3
    ) -> None:
        self._client = client
        self._rules = rules
        self._attempts = attempts

    async def get(self, task_id: int) -> Task:
        for attempt in range(1, self._attempts + 1):
            try:
                data = await self._client.fetch(task_id)
            except ConnectionError as error:
                if attempt == self._attempts:
                    raise RemoteRepositoryError(
                        f"Сховище недоступне, завдання № {task_id}"
                    ) from error
                await asyncio.sleep(0.1 * attempt)
            else:
                return parse_task(data, record_number=1, rules=self._rules)
        raise ValueError("Кількість спроб має бути додатною")
