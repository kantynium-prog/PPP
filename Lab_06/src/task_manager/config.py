"""Завантаження та перевірка YAML-конфігурації."""

import logging
import os
from pathlib import Path
from typing import Any

import yaml

from task_manager.exceptions import ConfigurationError
from task_manager.models import (
    AppConfig,
    LoggingConfig,
    OutputConfig,
    ProcessingConfig,
)

SCHEMA_VERSION = 1


def read_yaml(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as file:
            raw = yaml.safe_load(file)
    except FileNotFoundError as error:
        raise ConfigurationError(f"Файл конфігурації не знайдено: {path}") from error
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigurationError(f"Неможливо прочитати {path}") from error
    except yaml.YAMLError as error:
        raise ConfigurationError(f"Некоректний YAML у {path}") from error
    if not isinstance(raw, dict):
        raise ConfigurationError("Конфігурація має бути YAML-словником")
    return raw


def parse_bool(value: object, name: str) -> bool:
    # bool("false") повертає True, тому рядки не приводимо автоматично
    if not isinstance(value, bool):
        raise ConfigurationError(f"{name} має бути true або false")
    return value


def parse_choices(value: object, name: str) -> tuple[str, ...]:
    """Непорожній список унікальних рядків, приведених до нижнього регістру."""
    message = f"{name} має бути списком унікальних рядків"
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ConfigurationError(message)
    choices = tuple(item.strip().lower() for item in value)
    if not choices or "" in choices or len(set(choices)) != len(choices):
        raise ConfigurationError(message)
    return choices


def load_config(path: Path) -> AppConfig:
    """Читає конфігурацію; TASK_MANAGER_LOG_LEVEL перекриває рівень журналу."""
    raw = read_yaml(path)
    try:
        output, processing, log = raw["output"], raw["processing"], raw["logging"]
        version = raw["schema_version"]
        config = AppConfig(
            input_path=Path(raw["input"]["path"]),
            output=OutputConfig(
                path=Path(output["path"]),
                errors_path=Path(output["errors_path"]),
                backup=parse_bool(output["backup"], "output.backup"),
            ),
            processing=ProcessingConfig(
                allowed_priorities=parse_choices(
                    processing["allowed_priorities"], "processing.allowed_priorities"
                ),
                allowed_statuses=parse_choices(
                    processing["allowed_statuses"], "processing.allowed_statuses"
                ),
                skip_invalid=parse_bool(
                    processing["skip_invalid"], "processing.skip_invalid"
                ),
            ),
            logging=LoggingConfig(
                level=os.getenv("TASK_MANAGER_LOG_LEVEL", str(log["level"])).upper(),
                path=Path(log["path"]),
                max_bytes=int(log["max_bytes"]),
                backup_count=int(log["backup_count"]),
            ),
        )
    except KeyError as error:
        raise ConfigurationError(f"Відсутній ключ конфігурації: {error}") from error
    except (TypeError, ValueError) as error:
        raise ConfigurationError("Структура конфігурації некоректна") from error
    if version != SCHEMA_VERSION:
        raise ConfigurationError(f"Непідтримувана версія схеми: {version}")
    validate_config(config)
    return config


def validate_config(config: AppConfig) -> None:
    if config.logging.level not in logging.getLevelNamesMapping():
        raise ConfigurationError(f"Невідомий рівень logging: {config.logging.level}")
    if not config.input_path.is_file():
        raise ConfigurationError(f"Вхідний файл не знайдено: {config.input_path}")
