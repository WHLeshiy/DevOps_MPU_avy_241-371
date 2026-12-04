"""PostgreSQL custom-format backup and SAFE demo/test restore.

Use environment variables, never put passwords into command-line arguments.
"""

import argparse
import datetime
import os
import re
import subprocess
import sys
from pathlib import Path

from sqlalchemy.engine import make_url


def main_database_url():
    """Use DATABASE_URL from the environment or Pydantic's local .env settings."""
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    from src.config import settings  # imported lazily so --help needs no configuration

    return settings.DATABASE_URL


def connection_details(raw_url: str):
    url = make_url(raw_url)
    if url.drivername != "postgresql+psycopg" or not url.host or not url.database:
        raise ValueError("PostgreSQL psycopg URL with hostname and database required")
    env = os.environ.copy()
    if url.password is not None:
        env["PGPASSWORD"] = url.password
    # libpq takes the decoded password only from the child process environment.
    options = ["-h", url.host, "-p", str(url.port or 5432)]
    if url.username:
        options += ["-U", url.username]
    options += ["-d", url.database]
    return url, env, options


def backup():
    raw_url = os.environ.get("BACKUP_DATABASE_URL") or main_database_url()
    if not raw_url:
        raise ValueError("Set BACKUP_DATABASE_URL or DATABASE_URL in environment")
    url, env, options = connection_details(raw_url)
    output_dir = Path("backups")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_dir.chmod(0o700)
    safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", url.database)
    stamp = datetime.datetime.now(datetime.UTC).strftime("%Y%m%dT%H%M%S%fZ")
    dest = output_dir / f"{safe_name}_{stamp}.dump"
    old_mask = os.umask(0o077)
    try:
        result = subprocess.run(
            ["pg_dump", "-Fc", "--no-owner", "--no-acl", *options, "-f", str(dest)],
            env=env,
            check=False,
        )
        if result.returncode:
            dest.unlink(missing_ok=True)
            raise RuntimeError(f"pg_dump failed (exit {result.returncode})")
    finally:
        os.umask(old_mask)
    print(f"BACKUP_OK: {dest}")


def restore():
    raw_url = os.environ.get("RESTORE_DATABASE_URL")
    prod_url = main_database_url()
    file = os.environ.get("BACKUP_FILE")
    if not raw_url or not file:
        raise ValueError("Set RESTORE_DATABASE_URL and BACKUP_FILE")
    url, env, options = connection_details(raw_url)
    # Never restore over production. Demonstration DBs only.
    if not url.database.endswith(("_demo", "_test")):
        raise ValueError("Restore target database must end in _demo or _test")
    if prod_url:
        prod = make_url(prod_url)
        if (prod.host, prod.port or 5432, prod.database) == (
            url.host,
            url.port or 5432,
            url.database,
        ):
            raise ValueError("Restore target is the production database")
    if os.environ.get("RESTORE_CONFIRM") != "YES":
        raise ValueError("Set RESTORE_CONFIRM=YES for destructive demo restore")
    backup_path = Path(file)
    if not backup_path.is_file():
        raise FileNotFoundError(f"Backup does not exist: {backup_path}")
    subprocess.run(["pg_restore", "-l", str(backup_path)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(
        [
            "pg_restore",
            "--clean",
            "--if-exists",
            "--no-owner",
            "--no-acl",
            "--single-transaction",
            "--exit-on-error",
            *options,
            str(backup_path),
        ],
        env=env,
        check=True,
    )
    print(f"RESTORE_OK: {url.database} (from {backup_path.name})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["backup", "restore"])
    action = parser.parse_args().action
    try:
        backup() if action == "backup" else restore()
    except (ValueError, FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
