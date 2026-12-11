"""Моделі даних і конфігурації."""

from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Task:
    task_id: int
    title: str
    description: str
    priority: str
    status: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class OutputConfig:
    path: Path
    errors_path: Path
    backup: bool


@dataclass(frozen=True, slots=True)
class ProcessingConfig:
    allowed_priorities: tuple[str, ...]
    allowed_statuses: tuple[str, ...]
    skip_invalid: bool


@dataclass(frozen=True, slots=True)
class LoggingConfig:
    level: str
    path: Path
    max_bytes: int
    backup_count: int


@dataclass(frozen=True, slots=True)
class AppConfig:
    input_path: Path
    output: OutputConfig
    processing: ProcessingConfig
    logging: LoggingConfig


@dataclass
class ImportStatistics:
    total: int = 0
    valid: int = 0
    invalid: int = 0
    statuses: Counter[str] = field(default_factory=Counter)
