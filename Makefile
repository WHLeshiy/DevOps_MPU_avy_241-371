PYTHON = python

.PHONY: help setup run test quality migrate verify

help:
	@echo "Доступные команды:"
	@echo "  make setup   - установить зависимости"
	@echo "  make run     - запустить приложение"
	@echo "  make test    - запустить автоматические тесты"
	@echo "  make quality - проверить качество кода Ruff"
	@echo "  make migrate - создать таблицы базы данных"
	@echo "  make verify  - выполнить все обязательные проверки"

setup:
	@echo "==> Установка зависимостей..."
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt

run:
	@echo "==> Запуск приложения на http://127.0.0.1:8000"
	$(PYTHON) -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000

test:
	@echo "==> Запуск pytest..."
	$(PYTHON) -m pytest tests/ -v

quality:
	@echo "==> Запуск Ruff..."
	$(PYTHON) -m ruff check src/ tests/

migrate:
	@echo "==> Инициализация базы данных..."
	$(PYTHON) -c "from src.database import init_db; init_db()"

verify: quality test
	@echo "==> Все обязательные проверки успешно пройдены."s