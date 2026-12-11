"""Ієрархія винятків застосунку."""


class ApplicationError(Exception):
    """Базовий очікуваний виняток."""


class ConfigurationError(ApplicationError):
    """Конфігурація відсутня або некоректна."""


class DataError(ApplicationError):
    """Базовий виняток роботи з даними."""


class DataImportError(DataError):
    """Вхідний файл неможливо прочитати."""


class DataExportError(DataError):
    """Результат неможливо записати."""


class RecordValidationError(DataError):
    """Один запис із завданням некоректний."""

    def __init__(self, message: str, *, record_number: int, field: str) -> None:
        super().__init__(message)
        self.record_number = record_number
        self.field = field
