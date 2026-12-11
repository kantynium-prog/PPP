# Task Manager

REST API для керування завданнями. Лабораторна робота № 10, варіант 14.

Система зберігає завдання та користувачів, призначає виконавців, контролює зміну
статусу, шукає й фільтрує завдання, показує прострочені та рахує виконані.

## Вимоги

Python 3.11 або новіший. Для запуску в контейнері — Docker.

## Встановлення

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## Налаштування

Значення беруться зі змінних середовища, а якщо їх немає — з файлу `.env`:

```powershell
Copy-Item .env.example .env
```

| Змінна | Типове значення | Призначення |
|---|---|---|
| `ENVIRONMENT` | `development` | `development`, `test` або `production` |
| `DATABASE_URL` | `sqlite:///data/tasks.db` | Адреса бази даних |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `HOST` | `127.0.0.1` | Адреса сервера |
| `PORT` | `8000` | Порт сервера |
| `SEED_DEMO_DATA` | `false` | Додати демонстраційні завдання до порожньої бази |

Файл `.env` не зберігається в Git. Застосунок не потребує паролів і ключів.

## Запуск

```powershell
task-manager
```

Міграції бази застосовуються автоматично. Документація API:
<http://127.0.0.1:8000/docs>, перевірка стану: <http://127.0.0.1:8000/health>.

## API

| Метод | Шлях | Дія |
|---|---|---|
| GET | `/health` | Стан застосунку й бази |
| GET, POST | `/tasks` | Список із фільтрами, створення |
| GET, PATCH, DELETE | `/tasks/{task_id}` | Одне завдання |
| GET | `/tasks/overdue` | Прострочені завдання |
| GET | `/statistics` | Кількість за статусами, виконані, прострочені |
| GET, POST | `/users` | Список користувачів, додавання |
| GET | `/users/{user_id}/tasks` | Завдання користувача |
| POST | `/users/batch` | Завдання декількох користувачів паралельно |

Дозволені переходи статусу: `todo` ↔ `in_progress` ↔ `done`.

## Демонстраційний сценарій

Сервер запущено з `SEED_DEMO_DATA=true`:

```powershell
$api = "http://127.0.0.1:8000"
$body = @{ title = "Prepare demo"; priority = "high"; user_id = 1 } | ConvertTo-Json
$task = Invoke-RestMethod "$api/tasks" -Method Post -ContentType "application/json" -Body $body
Invoke-RestMethod "$api/tasks/$($task.id)" -Method Patch -ContentType "application/json" -Body '{"status": "in_progress"}'
Invoke-RestMethod "$api/tasks?status=in_progress&priority=high"
Invoke-RestMethod "$api/tasks/overdue"
Invoke-RestMethod "$api/statistics"
```

## Перевірка коду

```powershell
ruff check .
ruff format --check .
mypy src tests
pytest --cov
```

## Збирання пакета

```powershell
python -m build
```

У каталозі `dist` з'являться wheel і sdist.

## Docker

```powershell
docker build -t task-manager:1.0.0 .
docker run --rm -p 8000:8000 -e SEED_DEMO_DATA=true -v task_data:/app/data task-manager:1.0.0
```

або `docker compose up --build`. База лежить у volume `task_data`, тому дані
зберігаються після видалення контейнера.

## Структура

```text
src/task_manager/
├── api.py            endpoints
├── schemas.py        Pydantic schemas
├── services.py       бізнес-логіка
├── repositories.py   запити до бази
├── uow.py            транзакції
├── models.py         ORM-моделі
├── migrations/       міграції Alembic
├── client.py         асинхронний HTTP-клієнт
├── config.py         налаштування
└── main.py           запуск
```

## CI

GitHub Actions виконує ruff, mypy, pytest на Python 3.11–3.13, збирає пакет і
Docker image та перевіряє `/health` у контейнері:
[ci.yml](../.github/workflows/ci.yml).

[Історія змін](CHANGELOG.md) · [Звіт](report/Lab_10_Sorokovskyi.pdf)
