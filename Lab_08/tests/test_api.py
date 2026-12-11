from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

TASK = {"title": "Підготувати звіт", "priority": "high", "user_id": 3}


def test_root_and_openapi(client: TestClient) -> None:
    assert client.get("/").json()["docs"] == "/docs"
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/tasks", "/tasks/{task_id}", "/users/{user_id}/tasks"} <= set(paths)


def test_create_and_get_task(client: TestClient) -> None:
    created = client.post("/tasks", json=TASK | {"deadline": "2030-01-31"})
    assert created.status_code == 201
    body = created.json()
    assert (body["status"], body["deadline"]) == ("todo", "2030-01-31")
    assert body["user"] == {"id": 3, "name": "Марія Бойко"}
    assert client.get(created.headers["location"]).json() == body


def test_create_user(client: TestClient) -> None:
    created = client.post("/users", json={"name": "  Андрій Шевчук "})
    assert created.status_code == 201
    assert created.json()["name"] == "Андрій Шевчук"
    assert client.post("/users", json={"name": "Андрій Шевчук"}).status_code == 409
    assert len(client.get("/users").json()) == 4


@pytest.mark.parametrize(
    ("params", "ids"),
    [
        ({"status": "todo"}, [3, 4, 5, 6]),
        ({"priority": "high", "status": "todo"}, [3]),
        ({"user_id": 2}, [2, 5]),
        ({"text": "ТЕСТ"}, [3]),
        ({"sort": "priority", "descending": True, "limit": 3}, [1, 2, 3]),
        ({"sort": "deadline", "limit": 2, "offset": 4}, [5, 6]),
    ],
)
def test_query_parameters(
    client: TestClient, params: dict[str, Any], ids: list[int]
) -> None:
    response = client.get("/tasks", params=params)
    assert response.status_code == 200
    assert [task["id"] for task in response.json()] == ids


def test_assign_and_change_priority(client: TestClient) -> None:
    response = client.patch("/tasks/6", json={"user_id": 1, "priority": "high"})
    assert response.status_code == 200
    body = response.json()
    assert (body["user"]["id"], body["priority"]) == (1, "high")
    assert body["title"] == "Обрати логотип"
    cleared = client.patch("/tasks/6", json={"user_id": None}).json()
    assert cleared["user"] is None


def test_status_workflow(client: TestClient) -> None:
    response = client.patch("/tasks/3", json={"status": "done"})
    assert response.status_code == 409
    assert response.json()["error"] == "invalid_transition"
    for status in ("in_progress", "done"):
        assert client.patch("/tasks/3", json={"status": status}).is_success
    assert client.get("/tasks/3").json()["status"] == "done"


def test_rejected_transition_changes_nothing(client: TestClient) -> None:
    changes = {"status": "done", "priority": "low"}
    assert client.patch("/tasks/3", json=changes).status_code == 409
    assert client.get("/tasks/3").json()["priority"] == "high"


def test_delete_task(client: TestClient) -> None:
    response = client.delete("/tasks/1")
    assert (response.status_code, response.content) == (204, b"")
    assert client.get("/tasks/1").status_code == 404


def test_overdue(client: TestClient) -> None:
    assert [task["id"] for task in client.get("/tasks/overdue").json()] == [2, 3]
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    client.patch("/tasks/2", json={"deadline": tomorrow})
    assert [task["id"] for task in client.get("/tasks/overdue").json()] == [3]


def test_statistics(client: TestClient) -> None:
    assert client.get("/tasks/statistics").json() == {
        "total": 6,
        "by_status": {"todo": 4, "in_progress": 1, "done": 1},
        "completed": 1,
        "not_completed": 5,
        "overdue": 2,
    }


def test_user_tasks(client: TestClient) -> None:
    assert len(client.get("/users/2/tasks").json()) == 2
    assert client.get("/users/99/tasks").status_code == 404


@pytest.mark.parametrize(
    "changes",
    [
        {"title": " "},
        {"title": "а" * 121},
        {"priority": "urgent"},
        {"status": "done"},
        {"user_id": 0},
        {"deadline": "завтра"},
        {"color": "red"},
    ],
)
def test_invalid_task_is_rejected(client: TestClient, changes: dict[str, Any]) -> None:
    assert client.post("/tasks", json=TASK | changes).status_code == 422


@pytest.mark.parametrize("changes", [{}, {"title": None}, {"status": "closed"}])
def test_invalid_patch_is_rejected(client: TestClient, changes: dict[str, Any]) -> None:
    assert client.patch("/tasks/1", json=changes).status_code == 422


@pytest.mark.parametrize(
    ("method", "path", "json", "code", "error"),
    [
        ("GET", "/tasks/999", None, 404, "not_found"),
        ("DELETE", "/tasks/999", None, 404, "not_found"),
        ("PATCH", "/tasks/999", {"priority": "low"}, 404, "not_found"),
        ("POST", "/tasks", TASK | {"user_id": 999}, 404, "not_found"),
        ("POST", "/users", {"name": "Ігор Мельник"}, 409, "conflict"),
    ],
)
def test_structured_errors(
    client: TestClient,
    method: str,
    path: str,
    json: dict[str, Any] | None,
    code: int,
    error: str,
) -> None:
    response = client.request(method, path, json=json)
    assert response.status_code == code
    assert response.json()["error"] == error


@pytest.mark.parametrize(
    "params", [{"limit": 0}, {"limit": 101}, {"sort": "user"}, {"status": "closed"}]
)
def test_invalid_query(client: TestClient, params: dict[str, Any]) -> None:
    assert client.get("/tasks", params=params).status_code == 422
