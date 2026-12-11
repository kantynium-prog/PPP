"""Декілька справжніх компонентів разом із файловою системою."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest

from task_manager import main as application
from task_manager.board import TaskBoard
from task_manager.config import load_config
from task_manager.exceptions import RecordValidationError
from task_manager.exporters import JsonExporter
from task_manager.logging_config import configure_logging
from task_manager.models import ImportStatistics, ProcessingConfig, Task
from task_manager.remote import RemoteTaskRepository
from task_manager.repository import InMemoryTaskRepository
from task_manager.services import import_tasks, run_import

pytestmark = pytest.mark.integration


def test_import_change_status_export(config_path: Path, tmp_path: Path) -> None:
    assert application.run(config_path, finished_id=1) == 1
    data = json.loads((tmp_path / "out" / "tasks.json").read_text(encoding="utf-8"))
    assert [item["title"] for item in data] == ["Оформити README"]


def test_task_workflow_from_creation_to_done(tasks: list[Task], tmp_path: Path) -> None:
    board = TaskBoard(InMemoryTaskRepository(), Mock(), JsonExporter())
    board.add(tasks[2])
    board.change_status(3, "in_progress")
    board.change_status(3, "done")
    assert board.count_completed() == (1, 0)
    assert board.export(tmp_path / "done.json", status="done") == 1
    data = json.loads((tmp_path / "done.json").read_text(encoding="utf-8"))
    assert data[0]["status"] == "done"


def test_run_import_writes_errors_and_log(
    config_path: Path, tmp_path: Path, restore_logging: None
) -> None:
    config = load_config(config_path)
    configure_logging(config.logging)
    statistics, exported = run_import(config)
    assert (statistics.invalid, exported) == (1, 2)
    errors = (tmp_path / "out" / "errors.csv").read_text(encoding="utf-8")
    assert errors.splitlines()[1].startswith("2,status,")
    log = (tmp_path / "logs" / "app.log").read_text(encoding="utf-8")
    assert "Запис 2, поле status" in log


def test_strict_mode_stops_pipeline(tasks_csv: Path, rules: ProcessingConfig) -> None:
    statistics = ImportStatistics()
    strict = ProcessingConfig(
        rules.allowed_priorities, rules.allowed_statuses, skip_invalid=False
    )
    with pytest.raises(RecordValidationError):
        list(import_tasks(tasks_csv, rules=strict, statistics=statistics))
    assert (statistics.total, statistics.valid) == (2, 1)


@pytest.mark.asyncio
async def test_remote_task_is_added_and_exported(
    tasks: list[Task], rules: ProcessingConfig, tmp_path: Path
) -> None:
    client = AsyncMock()
    client.fetch.return_value = tasks[3].to_dict()
    board = TaskBoard(InMemoryTaskRepository(tasks[:2]), Mock(), JsonExporter())
    board.add(await RemoteTaskRepository(client, rules).get(4))
    assert board.export(tmp_path / "tasks.json", status="todo") == 1


def test_main_success(
    config_path: Path,
    tasks_csv: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    tasks_csv.write_text(
        "task_id,title,description,priority,status\n"
        "3,Звіт,,low,in_progress\n"
        "4,Реліз,,high,todo\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(config_path.parent)
    application.main()
    output = capsys.readouterr().out
    assert "[сповіщення] «Звіт»: in_progress → done" in output
    assert "Експортовано завдань: 1" in output


def test_main_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as info:
        application.main()
    assert info.value.code == 1
