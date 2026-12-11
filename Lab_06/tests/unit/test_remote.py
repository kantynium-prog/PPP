"""Асинхронне віддалене сховище."""

from unittest.mock import AsyncMock, call

import pytest

from task_manager.exceptions import RecordValidationError, RemoteRepositoryError
from task_manager.models import ProcessingConfig, Task
from task_manager.remote import RemoteTaskRepository


@pytest.fixture
def sleep(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """Замінює реальне очікування, щоб тест retry був миттєвим."""
    mock = AsyncMock()
    monkeypatch.setattr("task_manager.remote.asyncio.sleep", mock)
    return mock


@pytest.mark.asyncio
async def test_task_is_loaded(tasks: list[Task], rules: ProcessingConfig) -> None:
    client = AsyncMock()
    client.fetch.return_value = tasks[0].to_dict()
    assert await RemoteTaskRepository(client, rules).get(1) == tasks[0]
    client.fetch.assert_awaited_once_with(1)


@pytest.mark.asyncio
async def test_retry_after_temporary_failure(
    tasks: list[Task], rules: ProcessingConfig, sleep: AsyncMock
) -> None:
    client = AsyncMock()
    client.fetch.side_effect = [ConnectionError(), tasks[0].to_dict()]
    assert await RemoteTaskRepository(client, rules).get(1) == tasks[0]
    assert client.fetch.await_count == 2
    sleep.assert_awaited_once_with(0.1)


@pytest.mark.asyncio
async def test_permanent_failure(rules: ProcessingConfig, sleep: AsyncMock) -> None:
    client = AsyncMock()
    client.fetch.side_effect = ConnectionError("Network error")
    with pytest.raises(RemoteRepositoryError) as info:
        await RemoteTaskRepository(client, rules).get(1)
    assert isinstance(info.value.__cause__, ConnectionError)
    assert client.fetch.await_count == 3
    assert sleep.await_args_list == [call(0.1), call(0.2)]


@pytest.mark.asyncio
async def test_invalid_data_is_not_retried(rules: ProcessingConfig) -> None:
    client = AsyncMock()
    client.fetch.return_value = {"task_id": "abc"}
    with pytest.raises(RecordValidationError):
        await RemoteTaskRepository(client, rules).get(1)
    client.fetch.assert_awaited_once()


@pytest.mark.asyncio
async def test_zero_attempts(rules: ProcessingConfig) -> None:
    with pytest.raises(ValueError, match="спроб"):
        await RemoteTaskRepository(AsyncMock(), rules, attempts=0).get(1)
