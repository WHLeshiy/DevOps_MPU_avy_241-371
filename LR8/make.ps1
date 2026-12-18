# Windows PowerShell equivalent of Makefile targets. Requires PostgreSQL CLI for backup/restore.
param([Parameter(Position = 0)] [string]$Target = 'help')
$ErrorActionPreference = 'Stop'
$Python = if (Test-Path '.venv/Scripts/python.exe') { '.venv/Scripts/python.exe' } else { 'py' }
function RunPython([string[]]$Arguments) {
    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Python command failed ($LASTEXITCODE): $($Arguments -join ' ')" }
}
function DoVerify {
    New-Item -ItemType Directory -Force reports | Out-Null
    RunPython @('-m', 'ruff', 'check', 'src/', 'tests/', 'scripts/', 'alembic/')
    RunPython @('-m', 'ruff', 'format', '--check', 'src/', 'tests/', 'scripts/', 'alembic/')
    RunPython @('-m', 'bandit', '-r', 'src/', '-ll', '-ii', '-f', 'json', '-o', 'reports/bandit.json')
    RunPython @('-m', 'pytest', 'tests/', '-v', '--strict-markers', '--junitxml=reports/junit.xml', '--cov=src', '--cov-report=term-missing', '--cov-report=xml:reports/coverage.xml', '--cov-fail-under=40')
    Write-Host 'LR3 VERIFY: ALL CHECKS PASSED' -ForegroundColor Green
}
switch ($Target) {
    'setup' {
        & py -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Could not create virtual environment' }
        $Python = '.venv/Scripts/python.exe'
        RunPython @('-m', 'pip', 'install', '-r', 'requirements.txt')
    }
    'bootstrap' {
        & $PSCommandPath setup
        if ($LASTEXITCODE -ne 0) { throw 'Setup failed' }
        $Python = '.venv/Scripts/python.exe'
        RunPython @('-m', 'scripts.validate_config')
        RunPython @('-m', 'alembic', 'upgrade', 'head')
    }
    'run' { RunPython @('-m', 'uvicorn', 'src.main:app', '--host', '127.0.0.1', '--port', '8000') }
    'test' { New-Item -ItemType Directory -Force reports | Out-Null; RunPython @('-m', 'pytest', 'tests/', '-v', '--strict-markers', '--junitxml=reports/junit.xml', '--cov=src', '--cov-report=term-missing', '--cov-report=xml:reports/coverage.xml', '--cov-fail-under=40') }
    'quality' { RunPython @('-m', 'ruff', 'check', 'src/', 'tests/', 'scripts/', 'alembic/'); RunPython @('-m', 'ruff', 'format', '--check', 'src/', 'tests/', 'scripts/', 'alembic/') }
    'sast' { New-Item -ItemType Directory -Force reports | Out-Null; RunPython @('-m', 'bandit', '-r', 'src/', '-ll', '-ii', '-f', 'json', '-o', 'reports/bandit.json') }
    'migrate' { RunPython @('-m', 'alembic', 'upgrade', 'head') }
    'current' { RunPython @('-m', 'alembic', 'current') }
    'history' { RunPython @('-m', 'alembic', 'history', '--verbose') }
    'backup' { RunPython @('-m', 'scripts.db_cli', 'backup') }
    'restore' { RunPython @('-m', 'scripts.db_cli', 'restore') }
    'verify' { DoVerify }
    'up' { throw 'systemd service can only be managed on APP-SRV Linux: sudo systemctl start auctions' }
    'down' { throw 'systemd service can only be managed on APP-SRV Linux: sudo systemctl stop auctions' }
    'container-check' { Write-Host 'N/A: deployment for LR2 is without containers.' }
    default { Write-Host 'Targets: setup bootstrap run test quality sast migrate current history backup restore verify up down container-check' }
}
