"""REST API системи керування завданнями."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any

import httpx
from fastapi import Depends, FastAPI, Query, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import text as sql_text
from sqlalchemy.exc import SQLAlchemyError

from task_manager import __version__
from task_manager.client import TaskClient
from task_manager.config import Settings, get_settings
from task_manager.database import make_engine, make_session_factory
from task_manager.exceptions import ConstraintError, NotFoundError, TransitionError
from task_manager.repositories import SortField, TaskFilter
from task_manager.schemas import (
    ErrorResponse,
    Priority,
    StatisticsResponse,
    Status,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
    UserCreate,
    UserResponse,
    UsersBatchRequest,
    UserTasks,
)
from task_manager.services import NewTask, TaskService

logger = logging.getLogger(__name__)


def get_service(request: Request) -> TaskService:
    service: TaskService = request.app.state.service
    return service


def get_client(request: Request) -> TaskClient:
    client: TaskClient = request.app.state.client
    return client


Service = Annotated[TaskService, Depends(get_service)]
Client = Annotated[TaskClient, Depends(get_client)]
NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"model": ErrorResponse}}
CONFLICT: dict[int | str, dict[str, Any]] = {409: {"model": ErrorResponse}}


def error_response(code: int, error: str, detail: str) -> JSONResponse:
    return JSONResponse({"error": error, "detail": detail}, status_code=code)


def create_app(
    settings: Settings | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    """Фабрика застосунку: тести передають власні налаштування і transport."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = make_engine(settings.database_url)
        app.state.engine = engine
        app.state.service = TaskService(make_session_factory(engine))
        async with TaskClient(settings, transport) as client:
            app.state.client = client
            yield
        engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Система керування завданнями: завдання, виконавці та статистика",
        lifespan=lifespan,
    )

    @app.exception_handler(NotFoundError)
    async def handle_not_found(request: Request, error: NotFoundError) -> JSONResponse:
        return error_response(404, "not_found", str(error))

    @app.exception_handler(ConstraintError)
    async def handle_conflict(request: Request, error: ConstraintError) -> JSONResponse:
        return error_response(409, "conflict", str(error))

    @app.exception_handler(TransitionError)
    async def handle_transition(
        request: Request, error: TransitionError
    ) -> JSONResponse:
        return error_response(409, "invalid_transition", str(error))

    # Обробники з базою оголошено через def: SQLAlchemy тут синхронний, і FastAPI
    # виконує їх у пулі потоків, не блокуючи event loop.

    @app.get("/", tags=["service"])
    async def root() -> dict[str, str]:
        return {"name": settings.app_name, "docs": "/docs"}

    @app.get("/health", tags=["service"])
    def health(request: Request, response: Response) -> dict[str, str]:
        """200, якщо застосунок і база працюють; 503, якщо база недоступна."""
        database = "ok"
        try:
            with request.app.state.engine.connect() as connection:
                connection.execute(sql_text("SELECT 1"))
        except SQLAlchemyError:
            logger.exception("Database health check failed")
            database = "unavailable"
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "ok" if database == "ok" else "error",
            "environment": settings.environment,
            "database": database,
            "version": __version__,
        }

    @app.get("/tasks", response_model=list[TaskResponse], tags=["tasks"])
    def list_tasks(
        service: Service,
        status: Status | None = None,
        priority: Priority | None = None,
        user_id: Annotated[int | None, Query(gt=0)] = None,
        text: Annotated[str | None, Query(max_length=120)] = None,
        sort: SortField = "id",
        descending: bool = False,
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> Any:
        return service.search(
            TaskFilter(status, priority, user_id, text),
            sort=sort,
            descending=descending,
            limit=limit,
            offset=offset,
        )

    # має стояти перед /tasks/{task_id}, інакше "overdue" сприйметься як id
    @app.get("/tasks/overdue", response_model=list[TaskResponse], tags=["tasks"])
    def overdue_tasks(service: Service) -> Any:
        return service.overdue()

    @app.get("/statistics", response_model=StatisticsResponse, tags=["statistics"])
    def statistics(service: Service) -> Any:
        counts = service.count_by_status()
        total = sum(counts.values())
        return {
            "total": total,
            "by_status": counts,
            "completed": counts["done"],
            "not_completed": total - counts["done"],
            "overdue": len(service.overdue()),
        }

    @app.get(
        "/tasks/{task_id}",
        response_model=TaskResponse,
        responses=NOT_FOUND,
        tags=["tasks"],
    )
    def get_task(task_id: int, service: Service) -> Any:
        return service.get_task(task_id)

    @app.post(
        "/tasks",
        response_model=TaskResponse,
        status_code=status.HTTP_201_CREATED,
        responses=NOT_FOUND,
        tags=["tasks"],
    )
    def create_task(data: TaskCreate, service: Service, response: Response) -> Any:
        task = service.add_task(NewTask(**data.model_dump()))
        response.headers["Location"] = f"/tasks/{task.id}"
        return task

    @app.patch(
        "/tasks/{task_id}",
        response_model=TaskResponse,
        responses=NOT_FOUND | CONFLICT,
        tags=["tasks"],
    )
    def update_task(task_id: int, data: TaskUpdate, service: Service) -> Any:
        return service.update_task(task_id, **data.model_dump(exclude_unset=True))

    @app.delete(
        "/tasks/{task_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses=NOT_FOUND,
        tags=["tasks"],
    )
    def delete_task(task_id: int, service: Service) -> None:
        service.delete_task(task_id)

    @app.get("/users", response_model=list[UserResponse], tags=["users"])
    def list_users(service: Service) -> Any:
        return service.list_users()

    @app.post(
        "/users",
        response_model=UserResponse,
        status_code=status.HTTP_201_CREATED,
        responses=CONFLICT,
        tags=["users"],
    )
    def create_user(data: UserCreate, service: Service) -> Any:
        return service.add_user(data.name)

    @app.get(
        "/users/{user_id}/tasks",
        response_model=list[TaskResponse],
        responses=NOT_FOUND,
        tags=["users"],
    )
    def user_tasks(user_id: int, service: Service) -> Any:
        return service.tasks_of_user(user_id)

    @app.post("/users/batch", response_model=list[UserTasks], tags=["users"])
    async def users_batch(data: UsersBatchRequest, client: Client) -> Any:
        """Паралельно отримує завдання декількох користувачів через HTTP."""
        try:
            return await client.tasks_of_users(data.user_ids)
        except TimeoutError:
            return error_response(504, "timeout", "Пакетний запит перевищив ліміт часу")

    return app


app = create_app()
