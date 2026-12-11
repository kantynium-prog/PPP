from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from task_manager.api import create_app
from task_manager.config import Settings
from task_manager.main import prepare_database


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url=f"sqlite:///{(tmp_path / 'api.db').as_posix()}",
        seed_demo_data=True,
        backoff=0.001,
        concurrency=2,
    )
    prepare_database(settings)
    return settings


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as client:
        yield client
