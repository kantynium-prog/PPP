# Лабораторна робота № 2. Структури даних та функціональна декомпозиція

Варіант 14 — система керування завданнями.

Обробка списку завдань за допомогою `list`, `tuple`, `set`, `dict`, `Counter`,
`defaultdict` і `deque`, а також closures, decorators, `*args` і `**kwargs`.

## Встановлення

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## Запуск

```powershell
python -m task_manager.main        # демонстрація
python -m task_manager.benchmark   # порівняння list, set і dict
```

Список у `data.py` можна змінити або створити більший через `generate_tasks()`.

## Перевірка

```powershell
pytest
ruff check src tests
mypy src tests
```

[Звіт](report/Lab_02_Sorokovskyi.pdf)
