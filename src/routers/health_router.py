from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.config import settings
from src.database import get_db
from src.time_utils import utc_now

router = APIRouter(tags=["Health"])

DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get("/health")
def health_check(
    db: DatabaseSession,
):
    """Проверяет состояние приложения и базы данных."""
    db_status = "disconnected"

    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except SQLAlchemyError as exc:
        db_status = f"ошибка: {exc!s}"

    return {
        "status": "ok",
        "timestamp": utc_now().isoformat(),
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database": db_status,
    }