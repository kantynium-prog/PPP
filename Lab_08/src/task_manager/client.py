"""Асинхронний HTTP-клієнт: Task, gather, Semaphore, timeout і retry."""

import asyncio
from collections.abc import Sequence
from types import TracebackType
from typing import Any, Self

import httpx

from task_manager.config import ClientSettings


class TaskClient:
    def __init__(
        self,
        settings: ClientSettings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._semaphore = asyncio.Semaphore(settings.concurrency)
        self._http = httpx.AsyncClient(
            base_url=settings.base_url,
            timeout=settings.request_timeout,
            transport=transport,
        )

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self._http.aclose()

    async def get_json(self, path: str) -> Any:
        """GET із повторами. Відповіді 4xx не повторюються: вони не зміняться."""
        for attempt in range(self._settings.attempts):
            try:
                async with self._semaphore:
                    response = await self._http.get(path)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as error:
                client_error = (
                    isinstance(error, httpx.HTTPStatusError)
                    and error.response.status_code < 500
                )
                if client_error or attempt == self._settings.attempts - 1:
                    raise
            # exponential backoff; semaphore на час паузи вже звільнено
            await asyncio.sleep(self._settings.backoff * 2**attempt)
        raise ValueError("attempts має бути додатним")

    async def tasks_of_user(self, user_id: int) -> dict[str, Any]:
        """Збій одного користувача не скасовує результати решти."""
        try:
            tasks = await self.get_json(f"/users/{user_id}/tasks")
        except httpx.HTTPStatusError as error:
            status = error.response.status_code
            return {"user_id": user_id, "error": f"HTTP {status}"}
        except httpx.RequestError as error:
            return {"user_id": user_id, "error": type(error).__name__}
        return {"user_id": user_id, "tasks": tasks}

    async def tasks_of_users(self, user_ids: Sequence[int]) -> list[dict[str, Any]]:
        """Паралельні запити; порядок результатів відповідає user_ids."""
        async with asyncio.timeout(self._settings.total_timeout):
            tasks = [
                asyncio.create_task(self.tasks_of_user(user_id)) for user_id in user_ids
            ]
            return list(await asyncio.gather(*tasks))
