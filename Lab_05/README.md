# Лабораторна робота № 5. Обробка помилок, файли та серіалізація

Варіант 14 — система керування завданнями.

Імпорт завдань із CSV, JSON, JSON Lines або YAML, перевірка кожного запису
та атомарний експорт у JSON.

## Встановлення

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## Запуск

```powershell
python -m task_manager.main                # налаштування з config.yaml
python -m task_manager.main my.yaml        # інший файл налаштувань
python -m task_manager.experiments         # п'ять експериментів
```

| Результат | Файл |
|---|---|
| Коректні завдання | `output/tasks.json` |
| Некоректні записи | `output/invalid_tasks.csv` |
| Журнал | `logs/application.log` |

## Налаштування

`processing.skip_invalid: true` пропускає некоректні записи (tolerant mode),
`false` зупиняє імпорт на першому з них (strict mode). Рівень журналу можна
змінити через змінну середовища `TASK_MANAGER_LOG_LEVEL`.

Дозволені пріоритети й статуси задано списками `allowed_priorities` і
`allowed_statuses`. Щоб додати нове значення, код змінювати не потрібно.

## Перевірка

```powershell
pytest
ruff check src tests
mypy src tests
```

[Звіт](report/Lab_05_Sorokovskyi.pdf)
