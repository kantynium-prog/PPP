"""Налаштування: змінні середовища мають пріоритет над файлом .env."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Task Manager API"
    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite:///data/tasks.db"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    seed_demo_data: bool = False

    # параметри асинхронного HTTP-клієнта
    request_timeout: float = Field(default=5.0, gt=0)
    total_timeout: float = Field(default=15.0, gt=0)
    attempts: int = Field(default=3, ge=1)
    backoff: float = Field(default=0.2, ge=0)
    concurrency: int = Field(default=3, ge=1)

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @property
    def base_url(self) -> str:
        """Адреса власного API для пакетного запиту."""
        return f"http://127.0.0.1:{self.port}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
