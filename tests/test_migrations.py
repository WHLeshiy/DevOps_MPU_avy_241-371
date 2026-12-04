"""Destructive migration checks restricted to the isolated *_test PostgreSQL DB."""

import datetime

import pytest
from sqlalchemy import inspect, text

from alembic import command
from alembic.config import Config
from src.database import Base
from tests.conftest import engine

pytestmark = pytest.mark.migration


def config():
    return Config("alembic.ini")


def reset_migrations():
    # This file only runs under the global TEST_DATABASE_URL guard in conftest.
    # After Alembic's downgrade to base, 'alembic_version' remains but is empty.
    command.downgrade(config(), "base")
    Base.metadata.drop_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))


def test_migrations_create_clean_database():
    reset_migrations()
    try:
        command.upgrade(config(), "head")
        tables = set(inspect(engine).get_table_names())
        assert {"users", "lots", "bids", "sales", "alembic_version"}.issubset(tables)
        columns = {col["name"] for col in inspect(engine).get_columns("lots")}
        assert "category" in columns
        with engine.connect() as conn:
            assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar() == (
                "004_category_index"
            )
    finally:
        command.downgrade(config(), "base")


def test_migrations_preserve_filled_database():
    reset_migrations()
    try:
        command.upgrade(config(), "001_initial")
        now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
        with engine.begin() as conn:
            user_id = conn.execute(
                text("""INSERT INTO users (email, password_hash, full_name, role, created_at)
                        VALUES ('migration_demo@example.com', 'example', 'Before', 'seller', :now)
                        RETURNING id"""),
                {"now": now},
            ).scalar_one()
            lot_id = conn.execute(
                text("""INSERT INTO lots (title, starting_price, current_price,
                        min_bid_increment, status, seller_id, start_time, end_time, created_at)
                        VALUES ('Persisted lot', 100, 100, 10, 'ACTIVE', :uid, :now, :now, :now)
                        RETURNING id"""),
                {"uid": user_id, "now": now},
            ).scalar_one()
        command.upgrade(config(), "head")
        with engine.connect() as conn:
            assert (
                conn.execute(
                    text("SELECT category FROM lots WHERE id = :id"), {"id": lot_id}
                ).scalar_one()
                == "other"
            )
            assert (
                conn.execute(
                    text("SELECT full_name FROM users WHERE id = :id"), {"id": user_id}
                ).scalar_one()
                == "Before"
            )
        indexes = {index["name"] for index in inspect(engine).get_indexes("lots")}
        assert "ix_lots_category" in indexes
    finally:
        command.downgrade(config(), "base")
