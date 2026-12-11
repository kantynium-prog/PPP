"""Імпорт із політиками strict і tolerant та повний сценарій."""

import csv
import logging
from collections.abc import Iterator
from pathlib import Path

from task_manager.exceptions import DataExportError, RecordValidationError
from task_manager.exporters import get_exporter
from task_manager.files import AtomicWriter, logged_operation
from task_manager.models import AppConfig, ImportStatistics, ProcessingConfig, Task
from task_manager.readers import get_importer
from task_manager.validators import parse_task

logger = logging.getLogger(__name__)


def import_tasks(
    path: Path,
    *,
    rules: ProcessingConfig,
    statistics: ImportStatistics,
    errors: list[RecordValidationError] | None = None,
) -> Iterator[Task]:
    """Strict mode зупиняється на першій помилці, tolerant — пропускає запис."""
    seen: set[int] = set()
    for number, row in enumerate(get_importer(path).read(path), start=1):
        statistics.total += 1
        try:
            task = parse_task(row, record_number=number, rules=rules)
            if task.task_id in seen:
                raise RecordValidationError(
                    f"Повторний task_id: {task.task_id}",
                    record_number=number,
                    field="task_id",
                )
        except RecordValidationError as error:
            statistics.invalid += 1
            logger.warning("Запис %s, поле %s: %s", number, error.field, error)
            if not rules.skip_invalid:
                raise
            if errors is not None:
                errors.append(error)
            continue
        seen.add(task.task_id)
        statistics.valid += 1
        statistics.statuses[task.status] += 1
        yield task


def export_errors(errors: list[RecordValidationError], path: Path) -> None:
    try:
        with AtomicWriter(path) as file:
            writer = csv.writer(file)
            writer.writerow(("record", "field", "message"))
            writer.writerows((e.record_number, e.field, e) for e in errors)
    except OSError as error:
        raise DataExportError(f"Неможливо записати {path}") from error


def run_import(config: AppConfig) -> tuple[ImportStatistics, int]:
    statistics = ImportStatistics()
    errors: list[RecordValidationError] = []
    with logged_operation("Імпорт завдань"):
        tasks = import_tasks(
            config.input_path,
            rules=config.processing,
            statistics=statistics,
            errors=errors,
        )
        exporter = get_exporter(config.output.path)
        exported = exporter.export(
            tasks, config.output.path, backup=config.output.backup
        )
        export_errors(errors, config.output.errors_path)
    return statistics, exported
