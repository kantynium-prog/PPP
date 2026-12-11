from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from task_manager.api import create_app
from task_manager.main import prepare_database


@pytest.fixture
def url(tmp_path: Path) -> str:
    url = f"sqlite:///{(tmp_path / 'api.db').as_posix()}"
    prepare_database(url)
    return url


@pytest.fixture
def client(url: str) -> Iterator[TestClient]:
    with TestClient(create_app(url)) as client:
        yield client
