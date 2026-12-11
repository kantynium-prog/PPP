# Лабораторна робота № 8. Мережеве та асинхронне програмування. REST API

Варіант 14 — система керування завданнями.

REST API для завдань і користувачів на FastAPI та асинхронний клієнт на HTTPX.

## Встановлення

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## Запуск

```powershell
python -m task_manager.main
```

Сервер застосує міграції, додасть демонстраційні завдання та відкриє
<http://127.0.0.1:8000/docs>.

Паралельні запити до запущеного сервера виконуються в іншому терміналі:

```powershell
python -m task_manager.demo
```

## Endpoints

| Метод | Шлях | Дія |
|---|---|---|
| GET | `/tasks` | Список: `status`, `priority`, `user_id`, `text`, `sort`, `descending`, `limit`, `offset` |
| GET | `/tasks/{task_id}` | Одне завдання |
| POST | `/tasks` | Створити завдання (статус `todo`) |
| PATCH | `/tasks/{task_id}` | Змінити поля, статус, пріоритет, виконавця або термін |
| DELETE | `/tasks/{task_id}` | Видалити завдання |
| GET | `/tasks/overdue` | Прострочені невиконані завдання |
| GET | `/tasks/statistics` | Кількість за статусами, виконані, прострочені |
| GET, POST | `/users` | Список користувачів, додавання |
| GET | `/users/{user_id}/tasks` | Завдання користувача |
| POST | `/users/batch` | Завдання декількох користувачів паралельно |

Дозволені переходи: `todo` ↔ `in_progress` ↔ `done`. Інший перехід повертає 409.

## Перевірка

```powershell
pytest
ruff check src tests
mypy src tests
```

[Звіт](report/Lab_08_Sorokovskyi.pdf)
