"""Validate environment for a NEW installation without exposing secrets."""

import sys

from sqlalchemy.engine import make_url

from src.config import settings


def main():
    url = make_url(settings.DATABASE_URL)
    if url.drivername != "postgresql+psycopg" or not url.host or not url.database:
        print("ERROR: DATABASE_URL must point to a PostgreSQL host and database", file=sys.stderr)
        return 2
    if not settings.SECRET_KEY or settings.SECRET_KEY == "change-me":
        print("ERROR: replace the default SECRET_KEY with a random value", file=sys.stderr)
        return 2
    if settings.APP_ENV == "production" and len(settings.SECRET_KEY) < 32:
        print("ERROR: production SECRET_KEY must contain at least 32 characters", file=sys.stderr)
        return 2
    print(f"CONFIG_OK: host={url.host} database={url.database} env={settings.APP_ENV}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
