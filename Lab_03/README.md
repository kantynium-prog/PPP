# Лабораторна робота № 3. Ітератори, генератори та потокова обробка даних

Варіант 14 — система керування завданнями.

Лінивий конвеєр для CSV-списку завдань:
читання → очищення → розбір → валідація → фільтрація → перетворення → агрегація.

## Встановлення

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## Запуск

```powershell
python -m task_manager.main          # демонстрація
python -m task_manager.experiments   # eager і lazy, триває близько хвилини
```

Команди виконуються з каталогу `Lab_03`. Перший запуск створює
`data/tasks_100k.csv`, результат експорту записується в `output/urgent.jsonl`.

## Перевірка

```powershell
pytest
ruff check src tests
mypy src tests
```

[Звіт](report/Lab_03_Sorokovskyi.pdf)
