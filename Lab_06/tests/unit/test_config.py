"""YAML-конфігурація та змінні середовища."""

from pathlib import Path

import pytest

from task_manager.config import load_config
from task_manager.exceptions import ConfigurationError


def test_valid_configuration(config_path: Path) -> None:
    config = load_config(config_path)
    assert config.processing.allowed_priorities == ("low", "medium", "high")
    assert config.processing.allowed_statuses == ("todo", "in_progress", "done")
    assert config.logging.level == "INFO"


def test_environment_overrides_level(
    config_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TASK_MANAGER_LOG_LEVEL", "debug")
    assert load_config(config_path).logging.level == "DEBUG"


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("[low, medium, high]", "[]", "allowed_priorities"),
        ("[low, medium, high]", "[low, Low]", "унікальних"),
        ("[low, medium, high]", "[1, 2]", "рядків"),
        ("[todo, in_progress, done]", "done", "allowed_statuses"),
        ("max_bytes: 100000", "max_bytes: багато", "Структура"),
        ("skip_invalid: true", "skip_invalid: 'false'", "true або false"),
        ("level: INFO", "level: LOUD", "рівень"),
        ("schema_version: 1", "schema_version: 2", "версія"),
        ("backup: false", "copy: false", "backup"),
        ("tasks.csv", "absent.csv", "не знайдено"),
    ],
)
def test_invalid_configuration(
    config_path: Path, old: str, new: str, message: str
) -> None:
    text = config_path.read_text(encoding="utf-8")
    config_path.write_text(text.replace(old, new), encoding="utf-8")
    with pytest.raises(ConfigurationError, match=message):
        load_config(config_path)


@pytest.mark.parametrize("content", ["input: [", "- лише список"])
def test_malformed_yaml(tmp_path: Path, content: str) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_config(path)


def test_missing_or_unreadable_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="не знайдено"):
        load_config(tmp_path / "absent.yaml")
    binary = tmp_path / "binary.yaml"
    binary.write_bytes(b"\xff\xfe\xfa")
    with pytest.raises(ConfigurationError, match="прочитати"):
        load_config(binary)
