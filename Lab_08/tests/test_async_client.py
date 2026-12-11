"""Клієнт перевіряється без мережі: httpx.MockTransport і ASGITransport."""

import asyncio

import httpx
import pytest

from task_manager.api import create_app
from task_manager.client import TaskClient
from task_manager.config import ClientSettings

FAST = ClientSettings(base_url="http://test", backoff=0.001, concurrency=2)


@pytest.mark.asyncio
async def test_results_keep_order_and_isolate_errors() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        user_id = int(request.url.path.split("/")[2])
        if user_id == 2:
            return httpx.Response(404)
        return httpx.Response(200, json=[{"id": user_id}])

    async with TaskClient(FAST, httpx.MockTransport(handler)) as client:
        results = await client.tasks_of_users([3, 2, 1])
    assert results == [
        {"user_id": 3, "tasks": [{"id": 3}]},
        {"user_id": 2, "error": "HTTP 404"},
        {"user_id": 1, "tasks": [{"id": 1}]},
    ]


@pytest.mark.asyncio
async def test_retry_until_success() -> None:
    statuses = iter([503, 500, 200])
    transport = httpx.MockTransport(lambda _: httpx.Response(next(statuses), json=[]))
    async with TaskClient(FAST, transport) as client:
        assert await client.get_json("/tasks") == []
    assert next(statuses, None) is None


@pytest.mark.asyncio
@pytest.mark.parametrize(("status", "expected_calls"), [(404, 1), (503, 3)])
async def test_only_server_errors_are_retried(status: int, expected_calls: int) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status)

    async with TaskClient(FAST, httpx.MockTransport(handler)) as client:
        with pytest.raises(httpx.HTTPStatusError):
            await client.get_json("/tasks")
    assert calls == expected_calls


@pytest.mark.asyncio
async def test_network_error_is_reported() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("немає з'єднання")

    async with TaskClient(FAST, httpx.MockTransport(handler)) as client:
        result = await client.tasks_of_user(1)
    assert result == {"user_id": 1, "error": "ConnectError"}


@pytest.mark.asyncio
async def test_semaphore_limits_concurrency() -> None:
    active = peak = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01)
        active -= 1
        return httpx.Response(200, json=[])

    async with TaskClient(FAST, httpx.MockTransport(handler)) as client:
        await client.tasks_of_users(range(1, 9))
    assert peak == 2


async def slow_handler(request: httpx.Request) -> httpx.Response:
    await asyncio.sleep(1)
    return httpx.Response(200, json=[])


@pytest.mark.asyncio
async def test_batch_endpoint_calls_real_api(url: str) -> None:
    """Пакетний endpoint звертається до другого екземпляра API в пам'яті."""
    upstream = create_app(url)
    async with upstream.router.lifespan_context(upstream):
        app = create_app(url, FAST, httpx.ASGITransport(app=upstream))
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as http,
        ):
            response = await http.post("/users/batch", json={"user_ids": [2, 99]})
    assert response.status_code == 200
    first, second = response.json()
    assert [task["title"] for task in first["tasks"]] == [
        "Створити схему БД",
        "Підготувати реліз",
    ]
    assert second == {"user_id": 99, "tasks": [], "error": "HTTP 404"}


@pytest.mark.asyncio
async def test_batch_timeout_returns_504(url: str) -> None:
    settings = ClientSettings(base_url="http://test", total_timeout=0.02)
    app = create_app(url, settings, httpx.MockTransport(slow_handler))
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as http,
    ):
        response = await http.post("/users/batch", json={"user_ids": [1]})
    assert response.status_code == 504
