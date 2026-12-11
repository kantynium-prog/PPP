# Лабораторна робота № 7. Робота з базами даних у Python

Варіант 14 — система керування завданнями.

Завдання та користувачі в SQLite: SQLAlchemy ORM, репозиторії, Unit of Work, міграції
Alembic та окремі запити через DB-API.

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

Команда заново створює демонстраційну базу `data/tasks.db`.

## Міграції

```powershell
alembic upgrade head
alembic downgrade 0001
alembic history
```

Інша база задається змінною середовища `DATABASE_URL`.

## Перевірка

```powershell
pytest
ruff check src tests
mypy src tests
```

[Звіт](report/Lab_07_Sorokovskyi.pdf)
