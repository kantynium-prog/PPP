"""Демонстраційний сценарій."""

from collections.abc import Callable

from task_manager.adapters import JsonExporter
from task_manager.container import build_application
from task_manager.criteria import ByPriority, ByStatus, ByText
from task_manager.dto import TaskPayload, task_from_payload
from task_manager.exceptions import TaskError
from task_manager.services import ReportingService
from task_manager.value_objects import Priority, Status

PAYLOADS: list[tuple[str, TaskPayload]] = [
    (
        "Розробка",
        {
            "id": 1,
            "title": "Оновити залежності",
            "description": "Перевірити сумісність версій",
            "assignee_id": 1,
            "assignee": "Олена Коваль",
            "priority": "low",
            "status": "todo",
            "hours": 2,
        },
    ),
    (
        "Розробка",
        {
            "id": 2,
            "title": "Не працює пошук",
            "description": "Запит кирилицею повертає порожній список",
            "assignee_id": 1,
            "assignee": "Олена Коваль",
            "priority": "high",
            "status": "todo",
            "hours": 3,
            "steps": "ввести «тест» і натиснути Enter",
        },
    ),
    (
        "Розробка",
        {
            "id": 3,
            "title": "Експорт у JSON",
            "description": "Кнопка на сторінці звіту",
            "assignee_id": 2,
            "assignee": "Ігор Мельник",
            "priority": "medium",
            "status": "todo",
            "hours": 8,
            "acceptance": "файл відкривається без помилок",
        },
    ),
    (
        "Документація",
        {
            "id": 4,
            "title": "Описати API",
            "description": "Приклади запитів",
            "assignee_id": 1,
            "assignee": "Олена Коваль",
            "priority": "medium",
            "status": "todo",
            "hours": 4,
        },
    ),
]


def main() -> None:
    app = build_application()
    for board_name, payload in PAYLOADS:
        app.service.create(task_from_payload(payload), board_name)
    app.service.change_status(2, Status.IN_PROGRESS)
    app.service.change_status(2, Status.DONE)
    app.service.change_status(1, Status.IN_PROGRESS)
    app.service.change_status(4, Status.IN_PROGRESS)

    print(f"\n{app.project.name}: завдань — {len(app.project)}")
    for board in app.project.boards:
        print(f"{board.name} (завдань: {len(board)}, {board.total_estimate})")
        for task in board:
            print(f"  {task}")

    print("\nПріоритет від medium і статус in_progress (критерії поєднано через &):")
    active = ByPriority(Priority.MEDIUM) & ByStatus(Status.IN_PROGRESS)
    print(app.reporting.report(active))
    print("\nПошук «запит» у назві та описі:")
    print(app.reporting.report(ByText("запит")))
    done, left = app.reporting.count_completed()
    print(f"\nВиконано: {done}, не виконано: {left}")

    print("\nТой самий сервіс з іншим exporter (JSON):")
    print(ReportingService(app.tasks, JsonExporter()).report(ByText("json")))

    print("\nКонтроль помилок:")
    actions: list[Callable[[], object]] = [
        lambda: app.service.change_status(3, Status.DONE),
        lambda: app.service.change_status(2, Status.IN_PROGRESS),
        lambda: app.service.create(app.tasks.get(1), "Розробка"),
        lambda: setattr(app.tasks.get(1), "title", "   "),
        lambda: app.tasks.get(99),
    ]
    for action in actions:
        try:
            action()
        except TaskError as error:
            print(f"  {type(error).__name__}: {error}")


if __name__ == "__main__":
    main()
