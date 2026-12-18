import datetime
import hashlib
import hmac
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from src.config import settings
from src.database import get_db
from src.models import User
from src.time_utils import utc_now

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

DatabaseSession = Annotated[Session, Depends(get_db)]
AccessToken = Annotated[str, Depends(oauth2_scheme)]


def hash_password(password: str) -> str:
    """Хеширует пароль с помощью HMAC-SHA256."""
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        password.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Проверяет соответствие пароля сохранённому хешу."""
    return hmac.compare_digest(hash_password(plain_password), hashed_password)


def create_access_token(
    data: dict,
    expires_delta: datetime.timedelta | None = None,
) -> str:
    """Создаёт JWT access token."""
    to_encode = data.copy()

    if expires_delta is not None:
        expire = utc_now() + expires_delta
    else:
        expire = utc_now() + datetime.timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        )

    to_encode["exp"] = expire

    return jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def get_current_user(
    token: AccessToken,
    db: DatabaseSession,
) -> User:
    """Возвращает пользователя, указанного в JWT."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Недействительные учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )

        email = payload.get("sub")

        if email is None:
            raise credentials_exception

    except jwt.PyJWTError as exc:
        raise credentials_exception from exc

    user = db.query(User).filter(User.email == email).first()

    if user is None:
        raise credentials_exception

    return user
