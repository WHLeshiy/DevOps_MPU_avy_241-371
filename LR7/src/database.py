from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from src.config import settings

# Движок SQLAlchemy для PostgreSQL.
# pool_pre_ping проверяет соединение перед выдачей его из пула и помогает
# корректно переживать разрывы сетевого соединения с отдельным сервером БД.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
)

# Фабрика сессий базы данных.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для декларативных моделей SQLAlchemy.
Base = declarative_base()


def get_db():
    """
    Генератор зависимости FastAPI для получения сессии PostgreSQL.
    Гарантирует закрытие сессии после выполнения запроса.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Создаёт таблицы PostgreSQL в соответствии с моделями SQLAlchemy."""
    from src.models import Bid, Lot, Sale, User  # noqa: F401

    Base.metadata.create_all(bind=engine)
    print("Таблицы PostgreSQL успешно инициализированы!")
