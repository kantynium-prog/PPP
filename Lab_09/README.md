# Лабораторна робота № 9. Паралельність, багатопроцесність та оптимізація

Варіант 14 — система керування завданнями.

Профілювання обробки до 300 000 завдань і порівняння послідовного коду, потоків,
процесів, NumPy та кешу.

## Встановлення

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## Запуск

```powershell
python -m task_manager.main        # можливості, Lock і кеш
python -m task_manager.profiling   # cProfile і tracemalloc
python -m benchmarks.run           # повний набір замірів
```

Повний benchmark триває 5–15 хвилин залежно від комп'ютера. Результати
зберігаються в [benchmarks/results](benchmarks/results).

## Перевірка

```powershell
pytest
ruff check src tests
mypy src tests
```

[Звіт](report/Lab_09_Sorokovskyi.pdf)
