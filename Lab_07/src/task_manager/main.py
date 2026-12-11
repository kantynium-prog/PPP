"""Демонстрація persistence layer на базі data/tasks.db."""

from datetime import date
from pathlib import Path

from task_manager import dbapi, demo_data
from task_manager.database import make_engine, make_session_factory
from task_manager.exceptions import TransitionError
from task_manager.migrate import upgrade
from task_manager.models import Task
from task_manager.repositories import TaskFilter
from task_manager.services import TaskService

DATABASE = Path("data/tasks.db")


def show(task: Task) -> None:
    user = task.user.name if task.user else "без виконавця"
    print(f"  {task.id}. {task.title} [{task.priority}, {task.status}] — {user}")


def main() -> None:
    DATABASE.parent.mkdir(exist_ok=True)
    DATABASE.unlink(missing_ok=True)  # демонстрація щоразу починається з нуля
    url = f"sqlite:///{DATABASE.as_posix()}"
    upgrade(url)
    engine = make_engine(url)
    service = TaskService(make_session_factory(engine))
    demo_data.fill(service)

    print("Усі завдання за пріоритетом (ORM):")
    for task in service.search(sort="priority", descending=True):
        show(task)
    print("Пошук «ТЕСТ»:", [t.title for t in service.search(TaskFilter(text="ТЕСТ"))])
    waiting = service.search(TaskFilter(status="todo", priority="low"))
    print("todo + low:", [task.title for task in waiting])

    print("\nПрострочені завдання:")
    for task in service.overdue():
        assert task.deadline is not None
        days = (date.today() - task.deadline).days
        print(f"  {task.id}. {task.title}: прострочено на {days} дн.")

    print("\nПризначення, зміна пріоритету й видалення:")
    show(service.update_task(6, user_id=3, priority="medium"))
    service.delete_task(4)
    print("  за статусом:", service.count_by_status())
    done, left = service.count_completed()
    print(f"  виконано: {done}, не виконано: {left}")

    print("\nСтатистика виконавців (LEFT JOIN + GROUP BY):")
    for row in service.user_statistics():
        print(f"  {row.user:<15}завдань: {row.tasks}, виконано: {row.completed}")

    print("\nПакетна зміна статусу з помилкою в другому завданні:")
    try:
        service.change_statuses([2, 5], "done")
    except TransitionError as error:
        print(f"  ROLLBACK: {error}")
    print("  завдання 2 після відкату:", service.get_task(2).status)
    print("  перепризначено:", service.reassign([2, 5], 3))

    print("\nDB-API:")
    attack = "x' OR '1'='1"
    with dbapi.connect(DATABASE) as connection:
        print("  todo + high:", dbapi.filter_tasks(connection, "todo", "high"))
        safe = dbapi.filter_tasks(connection, "todo", attack)
        print("  ін'єкція, '?':", len(safe), "рядків")
        unsafe = dbapi.filter_tasks_unsafe(connection, "todo", attack)
        print("  ін'єкція, склеєний SQL:", len(unsafe), "рядків")
        print("\nСхема бази:")
        print("\n".join(dbapi.schema(connection)))
    engine.dispose()


if __name__ == "__main__":
    main()
