# Лабораторна робота № 6. Автоматизоване тестування Python-програм

Варіант 14 — система керування завданнями.

Unit та integration tests для створення завдань, зміни статусу, імпорту та експорту.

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

## Тести

```powershell
pytest                                             # усі тести
pytest tests/unit/test_board.py -v               # один файл
pytest -m integration                              # лише інтеграційні
pytest --cov --cov-branch --cov-report=html        # звіт у htmlcov/index.html
```

Мінімальне покриття (90 %) задано в `pyproject.toml`.

У `experiments/` лежать навмисно слабкі, неповні та нестабільні тести. Вони не
входять до основного набору, а `test_strong.py` має завершуватися помилкою:

```powershell
pytest experiments/test_weak.py experiments/test_strong.py
python -m experiments.flaky
```

[Звіт](report/Lab_06_Sorokovskyi.pdf)
