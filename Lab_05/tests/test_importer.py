import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from task_manager.config import load_config
from task_manager.exceptions import (
    ConfigurationError,
    DataExportError,
    DataImportError,
    RecordValidationError,
)
from task_manager.exporters import JsonExporter, JsonLinesExporter, get_exporter
from task_manager.files import AtomicWriter
from task_manager.generator import PRIORITIES, STATUSES, generate_tasks
from task_manager.models import ImportStatistics, ProcessingConfig, Task
from task_manager.readers import get_importer
from task_manager.services import import_tasks, run_import
from task_manager.validators import parse_task

TOLERANT = ProcessingConfig(PRIORITIES, STATUSES, True)
STRICT = ProcessingConfig(PRIORITIES, STATUSES, False)
TASK = Task(1, "Написати тести", "Сервіси", "high", "todo")


def write_config(root: Path, text: str = "", **changes: str) -> Path:
    values = {
        "priorities": "[low, medium, high]",
        "skip_invalid": "true",
        "level": "INFO",
    } | changes
    path = root / "config.yaml"
    path.write_text(
        text
        or f"""
schema_version: 1
input: {{path: "{(root / "tasks.csv").as_posix()}"}}
output:
  path: "{(root / "out/tasks.json").as_posix()}"
  errors_path: "{(root / "out/errors.csv").as_posix()}"
  backup: true
processing:
  allowed_priorities: {values["priorities"]}
  allowed_statuses: [todo, in_progress, done]
  skip_invalid: {values["skip_invalid"]}
logging:
  level: {values["level"]}
  path: "{(root / "app.log").as_posix()}"
  max_bytes: 1000
  backup_count: 1
""",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "tasks.csv"
    generate_tasks(path, 100, 5)
    return path


def test_valid_record_is_normalized() -> None:
    row = {"task_id": " 7 ", "title": " Звіт ", "priority": "HIGH", "status": "Done"}
    task = parse_task(row, record_number=1, rules=STRICT)
    assert task == Task(7, "Звіт", "", "high", "done")


def test_allowed_values_come_from_rules() -> None:
    rules = ProcessingConfig(("urgent",), ("new",), False)
    row = {**TASK.to_dict(), "priority": "urgent", "status": "new"}
    assert parse_task(row, record_number=1, rules=rules).priority == "urgent"
    with pytest.raises(RecordValidationError):
        parse_task(TASK.to_dict(), record_number=1, rules=rules)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("task_id", "0"),
        ("task_id", "wrong"),
        ("title", "  "),
        ("title", None),
        ("priority", "urgent"),
        ("status", "closed"),
    ],
)
def test_invalid_field_is_reported(field: str, value: str | None) -> None:
    with pytest.raises(RecordValidationError) as info:
        parse_task({**TASK.to_dict(), field: value}, record_number=7, rules=STRICT)
    assert (info.value.field, info.value.record_number) == (field, 7)


def test_exception_chaining() -> None:
    with pytest.raises(RecordValidationError) as info:
        parse_task({**TASK.to_dict(), "task_id": "x"}, record_number=1, rules=STRICT)
    assert isinstance(info.value.__cause__, ValueError)


def test_strict_and_tolerant_modes(source: Path) -> None:
    stats = ImportStatistics()
    assert len(list(import_tasks(source, rules=TOLERANT, statistics=stats))) == 100
    assert (stats.total, stats.invalid) == (105, 5)
    stats = ImportStatistics()
    with pytest.raises(RecordValidationError):
        list(import_tasks(source, rules=STRICT, statistics=stats))
    assert stats.invalid == 1


def test_duplicate_id_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "tasks.jsonl"
    JsonLinesExporter().export([TASK, TASK], path)
    stats = ImportStatistics()
    errors: list[RecordValidationError] = []
    found = import_tasks(path, rules=TOLERANT, statistics=stats, errors=errors)
    assert list(found) == [TASK]
    assert (stats.invalid, stats.statuses["todo"]) == (1, 1)
    assert (errors[0].field, errors[0].record_number) == ("task_id", 2)


def test_full_import_creates_outputs_and_backup(source: Path, tmp_path: Path) -> None:
    config = load_config(write_config(tmp_path))
    run_import(config)
    statistics, exported = run_import(config)
    assert exported == statistics.valid == 100
    data = json.loads(config.output.path.read_text(encoding="utf-8"))
    assert len(data) == 100
    assert config.output.path.with_suffix(".json.bak").exists()
    errors = config.output.errors_path.read_text(encoding="utf-8").splitlines()
    assert len(errors) == 6


@pytest.mark.parametrize("name", ["tasks.json", "tasks.jsonl"])
def test_round_trip(tmp_path: Path, name: str) -> None:
    path = tmp_path / name
    assert get_exporter(path).export([TASK, TASK], path) == 2
    assert list(get_importer(path).read(path)) == [TASK.to_dict()] * 2


def test_yaml_import_and_empty_json(tmp_path: Path) -> None:
    path = tmp_path / "tasks.yaml"
    path.write_text("- {task_id: 1, title: Звіт}\n", encoding="utf-8")
    assert list(get_importer(path).read(path)) == [{"task_id": 1, "title": "Звіт"}]
    output = tmp_path / "empty.json"
    JsonExporter().export([], output)
    assert json.loads(output.read_text()) == []


def test_import_errors(tmp_path: Path) -> None:
    with pytest.raises(DataImportError, match="формат"):
        get_importer(Path("tasks.xlsx"))
    with pytest.raises(DataExportError):
        get_exporter(Path("tasks.xlsx"))
    broken = tmp_path / "broken.jsonl"
    broken.write_text("{oops\n", encoding="utf-8")
    with pytest.raises(DataImportError, match="рядку 1"):
        list(get_importer(broken).read(broken))
    missing = tmp_path / "missing.csv"
    with pytest.raises(DataImportError) as info:
        list(get_importer(missing).read(missing))
    assert isinstance(info.value.__cause__, FileNotFoundError)
    missing.write_text("task_id,title\n1,А\n", encoding="utf-8")
    with pytest.raises(DataImportError, match="description, priority, status"):
        list(get_importer(missing).read(missing))


def test_failed_export_keeps_previous_file(tmp_path: Path) -> None:
    output = tmp_path / "tasks.jsonl"
    output.write_text("old valid data", encoding="utf-8")

    def broken() -> Iterator[Task]:
        yield TASK
        raise RuntimeError("збій")

    with pytest.raises(RuntimeError):
        JsonLinesExporter().export(broken(), output)
    assert output.read_text(encoding="utf-8") == "old valid data"
    assert list(tmp_path.glob("*.tmp")) == []


def test_atomic_writer_success(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "a.txt"
    with AtomicWriter(path) as file:
        file.write("дані")
        assert not path.exists()
    assert path.read_text(encoding="utf-8") == "дані"


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"priorities": "[]"}, "allowed_priorities"),
        ({"priorities": "[low, low]"}, "унікальних"),
        ({"skip_invalid": "'false'"}, "true або false"),
        ({"level": "LOUD"}, "рівень"),
        ({"priorities": "high"}, "списком"),
    ],
)
def test_invalid_configuration(
    source: Path, tmp_path: Path, changes: dict[str, str], message: str
) -> None:
    with pytest.raises(ConfigurationError, match=message):
        load_config(write_config(tmp_path, **changes))


@pytest.mark.parametrize("text", ["input: [", "- список", "schema_version: 1"])
def test_broken_yaml(tmp_path: Path, text: str) -> None:
    with pytest.raises(ConfigurationError):
        load_config(write_config(tmp_path, text))


def test_missing_files(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="не знайдено"):
        load_config(tmp_path / "absent.yaml")
    with pytest.raises(ConfigurationError, match="Вхідний файл"):
        load_config(write_config(tmp_path))


def test_environment_overrides_log_level(
    source: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TASK_MANAGER_LOG_LEVEL", "debug")
    assert load_config(write_config(tmp_path)).logging.level == "DEBUG"
