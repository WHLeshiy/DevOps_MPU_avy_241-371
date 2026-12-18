from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Конфигурация приложения.

    Значения задаются через системные переменные окружения
    или локальный файл .env. Строка подключения к БД обязательна
    и должна указывать на PostgreSQL.
    """

    APP_NAME: str = "Auctions Platform API"
    APP_ENV: str = "development"
    DEBUG: bool = True

    PORT: int = 8000
    HOST: str = "127.0.0.1"

    SECRET_KEY: str = "change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_postgresql_url(cls, value: str) -> str:
        """Запрещает случайный запуск приложения с SQLite или другой СУБД."""
        if not value.startswith("postgresql+psycopg://"):
            raise ValueError(
                "DATABASE_URL должен использовать PostgreSQL через драйвер psycopg: "
                "postgresql+psycopg://..."
            )
        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )


settings = Settings()
