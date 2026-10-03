from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Конфигурация приложения.

    Значения можно задавать через:
    - системные переменные окружения;
    - локальный файл .env.

    Если значение отсутствует, используется значение по умолчанию.
    """

    APP_NAME: str = "Auctions Platform API"
    APP_ENV: str = "development"
    DEBUG: bool = True

    PORT: int = 8000
    HOST: str = "0.0.0.0"

    SECRET_KEY: str = "change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = "sqlite:///./auctions.db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()