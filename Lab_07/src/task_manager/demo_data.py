"""Демонстраційні користувачі та завдання."""

from datetime import date, timedelta

from task_manager.services import NewTask, TaskService

USERS = ("Олена Коваль", "Ігор Мельник", "Марія Бойко")


def fill(service: TaskService, today: date | None = None) -> None:
    """Терміни рахуються від поточної дати, щоб завжди були прострочені."""
    today = today or date.today()

    def day(offset: int) -> date:
        return today + timedelta(days=offset)

    olena, ihor, maria = (service.add_user(name).id for name in USERS)
    for task in (
        NewTask("Описати вимоги", "Побажання команди", "high", olena, day(-10)),
        NewTask("Створити схему БД", "Таблиці users і tasks", "high", ihor, day(-5)),
        NewTask("Написати тести", "CRUD, фільтри, rollback", "high", maria, day(-1)),
        NewTask("Оформити README", "Запуск і міграції", "low", olena, day(3)),
        NewTask("Підготувати реліз", "Версія 1.0", "medium", ihor, day(7)),
        NewTask("Обрати логотип", priority="low"),
    ):
        service.add_task(task)
    service.change_statuses([1, 2], "in_progress")
    service.change_statuses([1], "done")
