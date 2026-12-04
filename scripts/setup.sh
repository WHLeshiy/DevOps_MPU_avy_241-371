#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
printf '\nNext: provide DATABASE_URL and TEST_DATABASE_URL using env or .env, then make migrate / make verify.\n'
