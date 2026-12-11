"""Конфігурація, health endpoint, міграції та запуск."""

import logging
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect

from task_manager import main as application
from task_manager.api import create_app
from task_manager.config import Settings, get_settings
from task_manager.migrate import downgrade, upgrade


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("ENVIRONMENT", "DATABASE_URL", "LOG_LEVEL", "PORT"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings(_env_file=None)
    assert (settings.environment, settings.log_level) == ("development", "INFO")
    assert settings.base_url == "http://127.0.0.1:8000"


def test_environment_has_priority_over_env_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("LOG_LEVEL=DEBUG\nPORT=9000\n", encoding="utf-8")
    monkeypatch.delenv("PORT", raising=False)
    monkeypatch.setenv("LOG_LEVEL", "ERROR")
    settings = Settings(_env_file=env_file)
    assert (settings.log_level, settings.port) == ("ERROR", 9000)


@pytest.mark.parametrize(
    ("name", "value"),
    [("ENVIRONMENT", "staging1"), ("LOG_LEVEL", "LOUD"), ("PORT", "70000")],
)
def test_invalid_environment(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "environment": "test",
        "database": "ok",
        "version": "1.0.0",
    }


def test_health_reports_unavailable_database(tmp_path: Path) -> None:
    url = f"sqlite:///{(tmp_path / 'absent' / 'tasks.db').as_posix()}"
    with TestClient(create_app(Settings(_env_file=None, database_url=url))) as client:
        response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"


def test_index_migration(tmp_path: Path) -> None:
    url = f"sqlite:///{(tmp_path / 'indexes.db').as_posix()}"

    def indexes() -> set[str | None]:
        engine = create_engine(url)
        names = {index["name"] for index in inspect(engine).get_indexes("tasks")}
        engine.dispose()
        return names

    upgrade(url)
    assert {"ix_tasks_status", "ix_tasks_user_id"} <= indexes()
    downgrade(url, "0002")
    assert indexes() == {"ix_tasks_deadline"}


def test_demo_data_is_added_once(settings: Settings, client: TestClient) -> None:
    application.prepare_database(settings)
    assert client.get("/statistics").json()["total"] == 6


def test_password_is_not_logged(
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(application, "upgrade", Mock())
    changed = settings.model_copy(
        update={
            "database_url": "postgresql://user:test-password@db/tasks",
            "seed_demo_data": False,
        }
    )
    with caplog.at_level(logging.INFO):
        application.prepare_database(changed)
    assert "user:***@db" in caplog.text
    assert "test-password" not in caplog.text


def test_main_starts_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    database = tmp_path / "nested" / "tasks.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database.as_posix()}")
    monkeypatch.setenv("PORT", "8123")
    run = Mock()
    monkeypatch.setattr("task_manager.main.uvicorn.run", run)
    monkeypatch.setattr(application, "configure_logging", Mock())
    get_settings.cache_clear()
    application.main()
    get_settings.cache_clear()
    assert database.exists()
    assert run.call_args.kwargs["port"] == 8123
