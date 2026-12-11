# Лабораторна робота № 4. Професійне ООП та система типів Python

Варіант 14 — система керування завданнями.

Об'єктна модель: завдання, помилки, нові можливості, дошки та проєкт. Використано
ABC, Protocol, Generic, TypedDict, dataclass, value objects і впровадження
залежностей. Правила зміни статусу винесено в окремі класи `TaskPolicy`.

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

## Перевірка

```powershell
pytest
ruff check src tests
mypy src tests
```

Приклад помилок, які знаходить mypy (команда навмисно завершується з помилкою):

```powershell
mypy experiments/type_errors.py
```

[Звіт](report/Lab_04_Sorokovskyi.pdf)
