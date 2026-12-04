import os

import pytest
from fastapi.testclient import TestClient
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool


class TestDatabaseSettings(BaseSettings):
    """Параметры рабочей и тестовой БД для безопасного запуска pytest."""

    DATABASE_URL: str | None = None
    TEST_DATABASE_URL: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


def validate_test_database_url(value: str | None, production_url: str | None) -> str:
    """Проверяет, что pytest использует отдельную PostgreSQL-базу *_test."""
    if not value:
        raise RuntimeError(
            "Для запуска тестов задайте TEST_DATABASE_URL в окружении или .env, "
            "например: postgresql+psycopg://auctions_test:password@127.0.0.1:5432/auctions_test"
        )

    try:
        test_url = make_url(value)
    except ArgumentError as exc:
        raise RuntimeError("TEST_DATABASE_URL содержит некорректный SQLAlchemy URL") from exc

    if test_url.drivername != "postgresql+psycopg":
        raise RuntimeError(
            "TEST_DATABASE_URL должен использовать PostgreSQL через драйвер psycopg: "
            "postgresql+psycopg://..."
        )

    if not test_url.database or not test_url.database.endswith("_test"):
        raise RuntimeError(
            "TEST_DATABASE_URL должен указывать на отдельную тестовую БД, "
            "имя которой заканчивается на '_test'."
        )

    if production_url:
        try:
            main_url = make_url(production_url)
        except ArgumentError as exc:
            raise RuntimeError("DATABASE_URL содержит некорректный SQLAlchemy URL") from exc

        # Compare actual destination; credentials or URL query parameters may differ.
        if (test_url.host, test_url.port or 5432, test_url.database) == (
            main_url.host,
            main_url.port or 5432,
            main_url.database,
        ):
            raise RuntimeError(
                "TEST_DATABASE_URL не должен совпадать с DATABASE_URL: "
                "тесты удаляют и пересоздают таблицы."
            )

    return value


test_settings = TestDatabaseSettings()
TEST_DATABASE_URL = validate_test_database_url(
    test_settings.TEST_DATABASE_URL,
    test_settings.DATABASE_URL,
)

# Импорты приложения ниже должны увидеть именно тестовую БД.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

from src.database import Base, get_db  # noqa: E402
from src.main import app  # noqa: E402

engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
    poolclass=NullPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture(scope="function", autouse=True)
def prepare_database(request):
    """Non-migration tests get an isolated schema; migration tests manage it themselves."""
    if request.node.get_closest_marker("migration") or request.node.get_closest_marker("unit"):
        yield
        return
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    try:
        yield
    finally:
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client():
    """Создает FastAPI TestClient, использующий только тестовую БД."""

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)

    try:
        yield test_client
    finally:
        test_client.close()
        app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def session():
    """Session bound to the isolated test database."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
