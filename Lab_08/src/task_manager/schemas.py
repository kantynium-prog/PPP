"""Pydantic schemas: контракт REST API."""

from datetime import date
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Name = Annotated[str, Field(min_length=2, max_length=120)]
Title = Annotated[str, Field(min_length=1, max_length=120)]
Description = Annotated[str, Field(max_length=500)]
Priority = Literal["low", "medium", "high"]
Status = Literal["todo", "in_progress", "done"]


class RequestModel(BaseModel):
    """Обрізає пробіли та відхиляє невідомі поля."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class UserCreate(RequestModel):
    name: Name


class TaskCreate(RequestModel):
    """Статус не передається: нове завдання завжди починається з todo."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Підготувати звіт",
                "description": "Додати приклади запитів",
                "priority": "high",
                "user_id": 1,
                "deadline": "2026-12-31",
            }
        }
    )

    title: Title
    description: Description = ""
    priority: Priority = "medium"
    user_id: int | None = Field(default=None, gt=0)
    deadline: date | None = None


class TaskUpdate(RequestModel):
    title: Title | None = None
    description: Description | None = None
    priority: Priority | None = None
    status: Status | None = None
    user_id: int | None = Field(default=None, gt=0)
    deadline: date | None = None

    @model_validator(mode="after")
    def check_changes(self) -> Self:
        changes: dict[str, Any] = self.model_dump(exclude_unset=True)
        if not changes:
            raise ValueError("потрібно передати хоча б одне поле")
        # null знімає виконавця або термін; решта колонок у базі NOT NULL
        nullable = {"user_id", "deadline"}
        empty = [k for k, v in changes.items() if v is None and k not in nullable]
        if empty:
            raise ValueError(f"поля не можуть бути null: {', '.join(empty)}")
        return self


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    priority: Priority
    status: Status
    deadline: date | None
    user: UserResponse | None


class StatisticsResponse(BaseModel):
    total: int
    by_status: dict[Status, int]
    completed: int
    not_completed: int
    overdue: int


class UsersBatchRequest(RequestModel):
    user_ids: list[Annotated[int, Field(gt=0)]] = Field(min_length=1, max_length=50)


class UserTasks(BaseModel):
    user_id: int
    tasks: list[TaskResponse] = []
    error: str | None = None


class ErrorResponse(BaseModel):
    error: str
    detail: str
