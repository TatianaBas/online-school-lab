# Онлайн-школа: приём сдач (ЛР 1)
**Траектория:** Python Core (Основной уровень)

Система принимает сдачи лабораторных из JSONL, валидирует их и сохраняет
принятые версии в in-memory репозитории.

## Требования

- Python 3.12 или новее

## Установка

```bash
python3 -m venv .venv
source .venv/bin/activate

pip install -e .
```

Для запуска тестов установите dev-зависимости:

```bash
pip install -e ".[dev]"
```

## Запуск импорта сдач

CLI читает `.jsonl` построчно, принимает корректные записи и продолжает работу
после ошибочных строк.

```bash
python -m school_lab.cli import submissions.jsonl
```

Пример вывода:

```json
{"accepted": ["sub-001", "sub-002", "sub-003", "sub-004"], "duplicate": [], "errors": []}
```

Импорт файла с ошибками:

```bash
python -m school_lab.cli import invalid_submissions.jsonl
```

Каждая ошибка содержит `line_no`, `code`, `field` и `message`.

## Анализаторы

- `LengthAnalyzer` — считает непустые строки `text` и `code`, возвращает `rubric_feedback` со `score=null`.
- `TemplateAnalyzer` — ищет точное совпадение блока строк разрешённого шаблона в `code`. Поиск идёт **без нормализации пробелов**: строки сравниваются как есть, символ в символ; границы строк определяет `splitlines()`, поэтому завершающий перевод строки не создаёт дополнительную строку. Совпадение с разрешённым шаблоном — допустимое наблюдение, а не основание санкции; `score=null`.

## Файлы данных

- `submissions.jsonl` — корректные сдачи;
- `invalid_submissions.jsonl` — строки с нарушениями формата и схемы;
- `assignments.json` — конфигурация заданий (шаблон и требования).

## Запуск тестов

```bash
pytest
```

Или подробно:

```bash
pytest -v
```

## Структура пакета

```text
src/school_lab/
├── __init__.py        # публичный API пакета
├── models.py          # Submission, AIDeclaration, Assignment, Evidence, Finding, отчёты
├── errors.py          # SubmissionError (code, field, message), AnalysisFailure
├── parsing.py         # строгий parse_submission и decode_json
├── hashing.py         # stable_hash и submission_hash (SHA-256)
├── repositories.py    # SubmissionRepository и InMemorySubmissionRepository
├── sources.py         # SubmissionSource, InMemorySource, JSONLSource
├── analyzers.py       # Analyzer, LengthAnalyzer, TemplateAnalyzer, реестр, AnalysisService
├── services.py        # SubmissionService.accept, import_source, import_jsonl
└── cli.py             # argparse-интерфейс school-lab import <path>
├── AI_USAGE.md
```
