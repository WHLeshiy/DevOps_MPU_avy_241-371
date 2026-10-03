from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from src.config import settings

# Настройка аргументов подключения для SQLite (разрешаем работу в разных потоках)
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

# Движок подключения к базе данных SQLAlchemy
engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False
)

# Фабрика сессий базы данных
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для декларативных моделей SQLAlchemy
Base = declarative_base()

def get_db():
    """
    Генератор зависимости (Dependency) для получения сессии базы данных FastAPI.
    Гарантирует закрытие сессии после выполнения запроса.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """
    Инициализация таблиц базы данных в соответствии с моделями SQLAlchemy.
    """
    from src.models import Bid, Lot, Sale, User  # noqa: F401
    Base.metadata.create_all(bind=engine)
    print("Таблицы базы данных успешно инициализированы!")

