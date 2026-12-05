import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """Схема создания нового пользователя (регистрация)."""

    email: EmailStr
    password: str = Field(..., min_length=4)
    full_name: str
    role: str = Field("buyer", pattern="^(buyer|seller|admin)$")


class UserLogin(BaseModel):
    """Схема входа в систему (авторизация)."""

    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """Схема ответа с данными пользователя."""

    id: int
    email: EmailStr
    full_name: str
    role: str
    balance: float
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """Схема ответа с JWT-токеном аутентификации."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class BidCreate(BaseModel):
    """Схема создания новой ставки на лот."""

    amount: float = Field(..., gt=0)


class BidResponse(BaseModel):
    """Схема ответа с данными о сделанной ставке."""

    id: int
    lot_id: int
    bidder_id: int
    amount: float
    created_at: datetime.datetime
    bidder_name: str | None = None

    model_config = ConfigDict(from_attributes=True)


class LotCreate(BaseModel):
    """Схема создания нового аукционного лота."""

    title: str = Field(..., min_length=2, max_length=255)
    description: str | None = None
    starting_price: float = Field(..., gt=0)
    min_bid_increment: float = Field(100.0, gt=0)
    duration_hours: int = Field(24, gt=0, le=720)
    category: Literal["art", "antiques", "electronics", "other"] = "other"



class LotResponse(BaseModel):
    """Схема ответа с полной информацией о лоте."""

    id: int
    category: str
    title: str
    description: str | None
    starting_price: float
    current_price: float
    min_bid_increment: float
    status: str
    seller_id: int
    seller_name: str | None = None
    start_time: datetime.datetime
    end_time: datetime.datetime
    created_at: datetime.datetime
    bids: list[BidResponse] = []

    model_config = ConfigDict(from_attributes=True)


class SaleResponse(BaseModel):
    """Схема ответа с информацией о проведенной сделке."""

    id: int
    lot_id: int
    buyer_id: int
    seller_id: int
    final_price: float
    closed_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
