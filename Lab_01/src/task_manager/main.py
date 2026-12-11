"""Точка входу: консольне меню керування завданнями."""

from task_manager.exceptions import TaskManagerError
from task_manager.models import Priority, Status, Task
from task_manager.services import (
    change_status,
    count_completed,
    create_task,
    filter_tasks,
    search_tasks,
    sort_by_priority,
)
from task_manager.validators import (
    parse_description,
    parse_id,
    parse_priority,
    parse_status,
    parse_title,
)

MENU = """
===== Система керування завданнями =====
1. Показати всі завдання
2. Створити завдання
3. Змінити статус
4. Фільтр за статусом і пріоритетом
5. Пошук
6. Виконані та невиконані
0. Вихід"""


def create_demo_tasks() -> list[Task]:
    return [
        Task(1, "Описати вимоги", "Зібрати побажання команди", Priority.HIGH),
        Task(2, "Налаштувати Git", "Репозиторій і .gitignore", Priority.MEDIUM),
        Task(3, "Написати README", "Встановлення та запуск", Priority.LOW),
        Task(4, "Створити модель", "Клас Task", Priority.HIGH, Status.DONE),
        Task(5, "Додати тести", "Сервіси та валідація", Priority.HIGH),
        Task(6, "Обрати ліцензію", "MIT або Apache", Priority.LOW, Status.DONE),
    ]


def print_tasks(tasks: list[Task]) -> None:
    if not tasks:
        print("Нічого не знайдено.")
        return
    print(f"\n{'№':>3}  {'Назва':<20}{'Пріоритет':<11}{'Статус':<13}Опис")
    print("-" * 76)
    for task in tasks:
        print(
            f"{task.id:>3}  {task.title:<20}{task.priority:<11}{task.status:<13}"
            f"{task.description}"
        )


def handle_command(command: str, tasks: list[Task]) -> None:
    if command == "1":
        print_tasks(sort_by_priority(tasks))
    elif command == "2":
        title = parse_title(input("Назва: "))
        description = parse_description(input("Опис: "))
        priority = parse_priority(input("Пріоритет (low, medium, high): "))
        task = create_task(tasks, title, description, priority)
        print(f"Створено завдання № {task.id}: «{task.title}»")
    elif command == "3":
        task_id = parse_id(input("Номер завдання: "))
        status = parse_status(input("Новий статус (todo, in_progress, done): "))
        task = change_status(tasks, task_id, status)
        print(f"«{task.title}»: статус {task.status}")
    elif command == "4":
        status_text = input("Статус (Enter — будь-який): ")
        priority_text = input("Пріоритет (Enter — будь-який): ")
        found = filter_tasks(
            tasks,
            status=parse_status(status_text) if status_text else None,
            priority=parse_priority(priority_text) if priority_text else None,
        )
        print_tasks(sort_by_priority(found))
    elif command == "5":
        print_tasks(search_tasks(tasks, input("Текст: ")))
    elif command == "6":
        done, left = count_completed(tasks)
        print(f"Виконано: {done}, не виконано: {left}")
    else:
        print("Невідома команда.")


def main() -> None:
    tasks = create_demo_tasks()
    while True:
        print(MENU)
        command = input("Оберіть команду: ").strip()
        if command == "0":
            print("До побачення!")
            return
        try:
            handle_command(command, tasks)
        except TaskManagerError as error:
            print(f"Помилка: {error}")


if __name__ == "__main__":
    main()
