# ЛР №3 — изменения проекта и соответствие заданию

Основа: существующий FastAPI + PostgreSQL проект ЛР №1–2. Существующую рабочую БД менять только после резервной копии и проверки миграций на отдельной копии.

| Пункт | Реализация | Как проверять |
|---|---|---|
| 1 | `scripts/setup.sh`, `make setup`, `make bootstrap`, `.venv` | `make bootstrap` для новой пустой БД после настройки окружения |
| 2 | `requirements.txt` с `==` основными версиями | `grep '==' requirements.txt` (транзитивные зависимости не зафиксированы!) |
| 3 | Makefile и `make.ps1` с полноценными действиями | `make help`, `make backup`, `make migrate` |
| 4 | Unit: `tests/unit/`; integration: `tests/test_*.py`, матрица ТЗ | `make test`, `docs/TEST_MATRIX.md` |
| 5 | Неверные JWT, неверные роли, 422, граничные ставки, истёкший лот | `make verify`; изменить условие `<` на `<=` и убедиться в падении |
| 6 | `TEST_DATABASE_URL`, guard `_test`, тестовые таблицы очищаются | `tests/conftest.py`; физически отдельная `auctions_test` |
| 7 | Ruff lint/format, Bandit SAST, pytest-cov, JUnit XML | `make verify`, каталог `reports/` |
| 8 | Alembic: `001_initial` + `002`, `003`, `004` | `make history`, `make migrate` |
| 9 | Проверка начальной и заполненной схемы | `tests/test_migrations.py`, `docs/LR3_DEFENSE.md` |
| 10 | Категории: `category`, API и веб-интерфейс | тесты `test_categories.py`, UI-фильтр |
| 11 | `scripts/db_cli.py` с `pg_dump -Fc` / `pg_restore` | `make backup`/`make restore` |
| 12 | Демонстрация восстановления повреждённых данных | `docs/LR3_DEFENSE.md` только на `_demo` |
| 13 | `verify` = lint, format, SAST, pytest, покрытие | `make verify`; CI для PR |
| 14 | Политика запрета пропусков и снижения порогов | `docs/QUALITY_POLICY.md`, GitHub branch protection вручную |
| 15 | Готовый процесс раздельных PR и review | `docs/LR3_GIT_WORKFLOW.md` + реальные PR по инструкциям |

## Важные исправления

- Первая ставка должна быть >= `current_price + min_bid_increment`, а не просто >= стартовой цены.
- `Sale` создаётся единожды при завершении лота с победившей ставкой; после обычной ставки записи сделки ещё нет.
- Создавать лоты может только `seller`; запрет реализован на сервере.
- `/health` при недоступности PostgreSQL отвечает HTTP 503 (без раскрытия подробностей ошибки).
- Автоматический `create_all()` при старте Uvicorn убран: управление схемой выполняет Alembic до запуска приложения.
- Веб-интерфейс показывает категории и учитывает минимальный шаг также при первой ставке.

## Ограничения и честная проверка

В среде подготовки архива **нет запущенного PostgreSQL и не установлены psycopg, Ruff, Bandit**. Выполнена компиляция Python (`compileall`) и статический аудит дерева; полный `make verify`, `pg_dump`/`pg_restore` и миграции на реальном PostgreSQL НЕ были выполнены здесь. Их обязательно запустить в CI/на стенде до сдачи. Не выдавать непроверенный сценарий за успешно проверенный.

`requirements.txt` фиксирует версии прямых зависимостей. Для полной byte-for-byte воспроизводимости транзитивных зависимостей можно дополнительно создать lock-файл после подтверждённой чистой установки.
