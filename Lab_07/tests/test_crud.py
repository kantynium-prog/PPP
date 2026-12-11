from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from task_manager.exceptions import ConstraintError, NotFoundError, TransitionError
from task_manager.services import NewTask, TaskService


def test_user_crud(empty: TaskService) -> None:
    user = empty.add_user("Олена Коваль")
    assert empty.get_user(user.id).name == "Олена Коваль"
    assert empty.rename_user(user.id, "Олена Бондар").name == "Олена Бондар"
    assert [u.name for u in empty.list_users()] == ["Олена Бондар"]
    empty.delete_user(user.id)
    with pytest.raises(NotFoundError):
        empty.get_user(user.id)


def test_user_name_is_unique(service: TaskService) -> None:
    with pytest.raises(ConstraintError):
        service.add_user("Ігор Мельник")
    assert len(service.list_users()) == 3


def test_create_and_read_task(service: TaskService) -> None:
    created = service.add_task(
        NewTask("Звіт", "PDF", "high", user_id=2, deadline=date(2026, 6, 1))
    )
    task = service.get_task(created.id)
    assert (task.title, task.priority, task.status) == ("Звіт", "high", "todo")
    assert task.deadline == date(2026, 6, 1)
    assert task.user is not None and task.user.name == "Ігор Мельник"


def test_update_priority_and_assignee(service: TaskService) -> None:
    service.update_task(6, priority="high", user_id=1)
    task = service.get_task(6)
    assert task.priority == "high"
    assert task.user is not None and task.user.id == 1
    service.update_task(6, user_id=None)
    assert service.get_task(6).user is None
    with pytest.raises(ValueError, match="color"):
        service.update_task(6, color="red")


def test_status_follows_workflow(service: TaskService) -> None:
    assert service.update_task(2, status="done").status == "done"
    assert service.update_task(2, status="done").status == "done"
    with pytest.raises(TransitionError, match="todo → done"):
        service.update_task(4, status="done")
    assert service.get_task(4).status == "todo"


def test_delete_task(service: TaskService) -> None:
    service.delete_task(1)
    assert len(service.search()) == 5
    with pytest.raises(NotFoundError):
        service.delete_task(1)


def test_user_tasks_relationship(service: TaskService) -> None:
    titles = [task.title for task in service.tasks_of_user(1)]
    assert titles == ["Описати вимоги", "Оформити README"]
    with pytest.raises(NotFoundError):
        service.tasks_of_user(99)


def test_deleting_user_keeps_tasks(service: TaskService) -> None:
    service.delete_user(1)
    assert len(service.search()) == 6
    assert service.get_task(1).user_id is None


@pytest.mark.parametrize(
    "task",
    [NewTask("  "), NewTask("Звіт", priority="urgent")],
    ids=["title", "priority"],
)
def test_constraints(service: TaskService, task: NewTask) -> None:
    with pytest.raises(ConstraintError) as info:
        service.add_task(task)
    assert isinstance(info.value.__cause__, IntegrityError)
    assert len(service.search()) == 6


def test_unknown_assignee(service: TaskService) -> None:
    with pytest.raises(NotFoundError, match="User"):
        service.add_task(NewTask("Звіт", user_id=99))
