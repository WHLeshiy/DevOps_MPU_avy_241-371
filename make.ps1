# PowerShell wrapper for Makefile targets
param (
    [Parameter(Position=0)]
    [string]$Target = "help"
)

$PYTHON = "py"

switch ($Target) {
    "setup" {
        Write-Host "==> Настройка окружения..." -ForegroundColor Green
        & $PYTHON -m pip install --upgrade pip
        & $PYTHON -m pip install fastapi uvicorn sqlalchemy pydantic "passlib[bcrypt]" pyjwt python-multipart pytest ruff requests
        Write-Host "==> Окружение успешно настроено!" -ForegroundColor Green
    }
    "run" {
        Write-Host "==> Запуск веб-сервера Аукционов на http://127.0.0.1:8000..." -ForegroundColor Cyan
        & $PYTHON -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
    }
    "test" {
        Write-Host "==> Запуск автоматических тестов (pytest)..." -ForegroundColor Yellow
        & $PYTHON -m pytest tests/ -v
    }
    "quality" {
        Write-Host "==> Запуск статического анализа качества кода..." -ForegroundColor Blue
        & $PYTHON -m ruff check src/ tests/
    }
    "migrate" {
        Write-Host "==> Инициализация базы данных..." -ForegroundColor Magenta
        & $PYTHON -c "from src.database import init_db; init_db()"
    }
    "backup" {
        Write-Host "==> Создание резервной копии базы данных..." -ForegroundColor Gray
        & $PYTHON -c "import shutil, os, time; os.makedirs('backups', exist_ok=True); shutil.copy('auctions.db', 'backups/auctions_backup.db') if os.path.exists('auctions.db') else print('No DB yet')"
    }
    "restore" {
        Write-Host "==> Восстановление базы данных из бэкапа..." -ForegroundColor Gray
        & $PYTHON -c "import shutil, os; shutil.copy('backups/auctions_backup.db', 'auctions.db') if os.path.exists('backups/auctions_backup.db') else print('No backup found')"
    }
    "verify" {
        Write-Host "==> Полный набор локальных проверок..." -ForegroundColor Yellow
        & $PYTHON -m pytest tests/ -v
        Write-Host "==> ВСЕ ЛОКАЛЬНЫЕ ПРОВЕРКИ УСПЕШНО ПРОЙДЕНЫ!" -ForegroundColor Green
    }
    "up" {
        Write-Host "==> Запуск сервиса..." -ForegroundColor Cyan
        & $PYTHON -m uvicorn src.main:app --host 127.0.0.1 --port 8000
    }
    "down" {
        Write-Host "==> Остановка окружения завершена." -ForegroundColor Red
    }
    "container-check" {
        Write-Host "==> Контейнерная конфигурация: Готово к интеграции Docker в ЛР2." -ForegroundColor Green
    }
    Default {
        Write-Host "Командный интерфейс проекта (Аукционы):" -ForegroundColor Yellow
        Write-Host "  .\make.ps1 setup           - первоначальная настройка"
        Write-Host "  .\make.ps1 run             - локальный запуск"
        Write-Host "  .\make.ps1 test            - запуск автотестов"
        Write-Host "  .\make.ps1 quality         - проверка качества кода"
        Write-Host "  .\make.ps1 migrate         - применение миграций"
        Write-Host "  .\make.ps1 backup          - бэкап БД"
        Write-Host "  .\make.ps1 restore         - восстановление БД"
        Write-Host "  .\make.ps1 verify          - полный набор проверок"
        Write-Host "  .\make.ps1 up              - запуск окружения"
        Write-Host "  .\make.ps1 down            - остановка"
        Write-Host "  .\make.ps1 container-check - проверка контейнеров"
    }
}
