PYTHON ?= .venv/bin/python
ALEMBIC ?= .venv/bin/alembic
ALEMBIC ?= .venv/bin/alembic
.PHONY: help setup bootstrap run test quality lint format sast migrate current history backup restore verify format-fix up down container-check

help:
	@echo 'setup     - create .venv and install pinned requirements'
	@echo 'bootstrap - one-command NEW-DB setup: venv, dependencies, config-check, migrate'
	@echo 'run       - run API in development mode (after migrate)'
	@echo 'test      - run tests with isolated TEST_DATABASE_URL and coverage reports'
	@echo 'quality   - Ruff lint and format check'
	@echo 'sast      - Bandit security analysis'
	@echo 'migrate   - apply Alembic migrations to DATABASE_URL'
	@echo 'current   - show current Alembic revision'
	@echo 'history   - show migration history'
	@echo 'backup    - pg_dump PostgreSQL database to backups/'
	@echo 'restore   - restore BACKUP_FILE to explicitly selected *_demo / *_test database'
	@echo 'verify    - mandatory quality gate: lint, format, SAST, tests and coverage'
	@echo 'format-fix - manually apply Ruff fixes before submitting PR'
	@echo 'up/down   - start/stop existing auctions systemd unit (server only)'
	@echo 'container-check - inspect container config if one exists (otherwise N/A)'

setup:
	python3 -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

bootstrap: setup
	$(PYTHON) -m scripts.validate_config
	$(ALEMBIC) upgrade head

run:
	$(PYTHON) -m uvicorn src.main:app --host 127.0.0.1 --port 8000

lint:
	$(PYTHON) -m ruff check src/ tests/ scripts/ alembic/

format:
	$(PYTHON) -m ruff format --check src/ tests/ scripts/ alembic/

quality: lint format

sast:
	@mkdir -p reports
	$(PYTHON) -m bandit -r src/ -ll -ii -f json -o reports/bandit.json

test:
	@mkdir -p reports
	$(PYTHON) -m pytest tests/ -v --strict-markers --junitxml=reports/junit.xml --cov=src --cov-report=term-missing --cov-report=xml:reports/coverage.xml --cov-fail-under=40

migrate:
	$(ALEMBIC) upgrade head

current:
	$(ALEMBIC) current

history:
	$(ALEMBIC) history --verbose

backup:
	$(PYTHON) -m scripts.db_cli backup

restore:
	$(PYTHON) -m scripts.db_cli restore

format-fix:
	$(PYTHON) -m ruff check --fix src/ tests/ scripts/ alembic/
	$(PYTHON) -m ruff format src/ tests/ scripts/ alembic/

verify: quality sast test
	@echo 'LR3 VERIFY: ALL CHECKS PASSED'

up:
	@command -v systemctl >/dev/null || { echo 'systemctl not available'; exit 2; }
	sudo systemctl start auctions

down:
	@command -v systemctl >/dev/null || { echo 'systemctl not available'; exit 2; }
	sudo systemctl stop auctions

container-check:
	@if [ -f compose.yaml ] || [ -f docker-compose.yml ]; then \
		command -v docker >/dev/null || { echo 'Docker not found'; exit 2; }; \
		docker compose config -q; \
	else echo 'N/A: project is deployed without containers (LR2)'; fi
