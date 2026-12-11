"""Читання завдань із CSV, JSON, JSON Lines та YAML."""

import csv
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Protocol

import yaml

from task_manager.exceptions import DataImportError

RawRecord = dict[str, Any]
REQUIRED_COLUMNS = frozenset({"task_id", "title", "description", "priority", "status"})


class Importer(Protocol):
    def read(self, path: Path) -> Iterator[RawRecord]: ...


class CsvImporter:
    """Потокове читання: в пам'яті лише поточний рядок."""

    def read(self, path: Path) -> Iterator[RawRecord]:
        try:
            with path.open("r", encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                missing = REQUIRED_COLUMNS - set(reader.fieldnames or ())
                if missing:
                    raise DataImportError(
                        f"Немає колонок: {', '.join(sorted(missing))}"
                    )
                yield from reader
        except (OSError, UnicodeDecodeError, csv.Error) as error:
            raise DataImportError(f"Неможливо прочитати файл: {path}") from error


class JsonLinesImporter:
    def read(self, path: Path) -> Iterator[RawRecord]:
        try:
            with path.open("r", encoding="utf-8") as file:
                for number, line in enumerate(file, start=1):
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError as error:
                        raise DataImportError(
                            f"Некоректний JSON у рядку {number}"
                        ) from error
        except (OSError, UnicodeDecodeError) as error:
            raise DataImportError(f"Неможливо прочитати файл: {path}") from error


class DocumentImporter:
    """JSON і YAML завантажуються цілком, бо масив є одним документом."""

    def read(self, path: Path) -> Iterator[RawRecord]:
        try:
            text = path.read_text(encoding="utf-8")
            data = json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)
        except (OSError, ValueError, yaml.YAMLError) as error:
            raise DataImportError(f"Неможливо прочитати файл: {path}") from error
        if not isinstance(data, list):
            raise DataImportError("Очікувався список записів")
        yield from data


IMPORTERS: dict[str, Importer] = {
    ".csv": CsvImporter(),
    ".jsonl": JsonLinesImporter(),
    ".json": DocumentImporter(),
    ".yaml": DocumentImporter(),
    ".yml": DocumentImporter(),
}


def get_importer(path: Path) -> Importer:
    try:
        return IMPORTERS[path.suffix.lower()]
    except KeyError as error:
        raise DataImportError(f"Непідтримуваний формат: {path.suffix}") from error
