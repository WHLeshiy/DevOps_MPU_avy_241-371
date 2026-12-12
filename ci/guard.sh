#!/bin/sh
# Read NUL-separated paths from git diff --no-renames -z.
set -eu
while IFS= read -r -d '' path; do
  case "$path" in
    tests|tests/*|Makefile|GNUmakefile|makefile|make.ps1|pyproject.toml|requirements*.txt|.git*|ci|ci/*|scripts|scripts/*|CODEOWNERS|Dockerfile*|.dockerignore|compose*.y*ml|infra|infra/*|monitoring|monitoring/*|.gitleaks*|.trivy*|ruff.toml|.ruff.toml|pytest.ini|tox.ini|setup.cfg|.coveragerc|.bandit|conftest.py|alembic.ini)
      echo "Critical file requires independent review: $path" >&2
      exit 42 ;;
  esac
done
