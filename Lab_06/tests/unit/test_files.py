"""Імпорт, експорт і context managers."""

import json
import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from task_manager.exceptions import DataExportError, DataImportError
from task_manager.exporters import get_exporter
from task_manager.files import AtomicWriter, logged_operation
from task_manager.models import ImportStatistics, ProcessingConfig, Task
from task_manager.readers import get_importer
from task_manager.services import import_tasks


@pytest.mark.parametrize("name", ["tasks.json", "tasks.jsonl"])
def test_export_and_import_round_trip(
    tmp_path: Path, tasks: list[Task], name: str
) -> None:
    path = tmp_path / name
    assert get_exporter(path).export(tasks, path) == 4
    assert list(get_importer(path).read(path)) == [t.to_dict() for t in tasks]


def test_empty_json_export_is_valid(tmp_path: Path) -> None:
    path = tmp_path / "empty.json"
    assert get_exporter(path).export([], path) == 0
    assert json.loads(path.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("name", ["tasks.json", "tasks.jsonl"])
def test_failed_export_keeps_old_data(
    tmp_path: Path, tasks: list[Task], name: str
) -> None:
    path = tmp_path / name
    path.write_text("old valid data", encoding="utf-8")

    def broken() -> Iterator[Task]:
        yield tasks[0]
        raise RuntimeError("збій")

    with pytest.raises(RuntimeError):
        get_exporter(path).export(broken(), path)
    assert path.read_text(encoding="utf-8") == "old valid data"
    assert not path.with_suffix(path.suffix + ".tmp").exists()


@pytest.mark.parametrize("name", ["tasks.json", "tasks.jsonl"])
def test_os_error_becomes_export_error(
    tmp_path: Path, tasks: list[Task], monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    def fail(*args: object) -> None:
        raise PermissionError("немає доступу")

    monkeypatch.setattr(Path, "replace", fail)
    with pytest.raises(DataExportError) as info:
        get_exporter(tmp_path / name).export(tasks, tmp_path / name)
    assert isinstance(info.value.__cause__, PermissionError)


def test_backup_contains_previous_version(tmp_path: Path) -> None:
    path = tmp_path / "a.json"
    for text in ("перша", "друга"):
        with AtomicWriter(path, backup=True) as file:
            file.write(text)
    assert path.read_text(encoding="utf-8") == "друга"
    assert (tmp_path / "a.json.bak").read_text(encoding="utf-8") == "перша"


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("a.csv", "task_id,title\n1,Звіт\n", "колонок"),
        ("a.json", "{broken", "прочитати"),
        ("a.json", '{"task_id": 1}', "список"),
        ("a.jsonl", "{broken\n", "рядку 1"),
        ("a.yaml", "a: [", "прочитати"),
    ],
)
def test_malformed_file(tmp_path: Path, name: str, content: str, message: str) -> None:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    with pytest.raises(DataImportError, match=message):
        list(get_importer(path).read(path))


@pytest.mark.parametrize("name", ["a.csv", "a.json", "a.jsonl"])
def test_missing_file(tmp_path: Path, name: str) -> None:
    path = tmp_path / name
    with pytest.raises(DataImportError) as info:
        list(get_importer(path).read(path))
    assert isinstance(info.value.__cause__, FileNotFoundError)


def test_unknown_formats() -> None:
    with pytest.raises(DataImportError):
        get_importer(Path("tasks.xlsx"))
    with pytest.raises(DataExportError):
        get_exporter(Path("tasks.xlsx"))


def test_malformed_record_is_counted(tasks_csv: Path, rules: ProcessingConfig) -> None:
    statistics = ImportStatistics()
    loaded = list(import_tasks(tasks_csv, rules=rules, statistics=statistics))
    assert [task.title for task in loaded] == ["Написати тести", "Оформити README"]
    assert (statistics.total, statistics.valid, statistics.invalid) == (3, 2, 1)


def test_logged_operation_uses_deterministic_time(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    moments = iter([10.0, 12.5])
    monkeypatch.setattr("task_manager.files.perf_counter", lambda: next(moments))
    with caplog.at_level(logging.INFO), logged_operation("Експорт"):
        pass
    assert caplog.messages == ["Експорт: початок", "Експорт: завершено за 2.5000 с"]


def test_logged_operation_reports_failure(caplog: pytest.LogCaptureFixture) -> None:
    with pytest.raises(RuntimeError), logged_operation("Експорт"):
        raise RuntimeError("збій")
    assert caplog.messages[-1] == "Експорт: помилка"


def test_duplicate_task_id_is_rejected(
    tmp_path: Path, tasks: list[Task], rules: ProcessingConfig
) -> None:
    path = tmp_path / "tasks.jsonl"
    get_exporter(path).export([tasks[0], tasks[0]], path)
    statistics = ImportStatistics()
    assert len(list(import_tasks(path, rules=rules, statistics=statistics))) == 1
    assert statistics.invalid == 1
