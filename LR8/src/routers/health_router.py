import os
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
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
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "database": "disconnected"},
        )

    return {
        "status": "ok",
        "timestamp": utc_now().isoformat(),
        "app_name": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database": "connected",
    }


@router.get("/version")
def version():
    return {"version": os.getenv("APP_VERSION", "local")}
