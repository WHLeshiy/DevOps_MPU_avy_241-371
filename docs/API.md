# Спецификация REST API — Система Аукционов

Интерактивная Swagger-документация доступна при запущенном приложении по адресу: `http://127.0.0.1:8000/docs`

---

## 1. Служебные эндпоинты

### `GET /health`
Проверка работоспособности системы (Health Check).
- **Ответ 200 OK**:
  ```json
  {
    "status": "ok",
    "timestamp": "2026-09-18T20:00:00Z",
    "app_name": "Auctions Platform API",
    "database": "connected"
  }
  ```

---

## 2. Аутентификация (`/api/auth`)

### `POST /api/auth/register`
Регистрация нового пользователя.
- **Тело запроса**:
  ```json
  {
    "email": "user@example.com",
    "password": "securepassword123",
    "full_name": "Иван Иванов",
    "role": "buyer"
  }
  ```
- **Ответ 201 Created**:
  ```json
  {
    "id": 1,
    "email": "user@example.com",
    "full_name": "Иван Иванов",
    "role": "buyer",
    "balance": 10000.0
  }
  ```

### `POST /api/auth/login`
Аутентификация и получение JWT-токена.
- **Тело запроса**:
  ```json
  {
    "email": "user@example.com",
    "password": "securepassword123"
  }
  ```
- **Ответ 200 OK**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1Ni...",
    "token_type": "bearer",
    "user": {
      "id": 1,
      "email": "user@example.com",
      "role": "buyer"
    }
  }
  ```

---

## 3. Аукционы и Лоты (`/api/lots`)

### `GET /api/lots`
Получение списка всех лотов.
- **Параметры**: `status` (ACTIVE, COMPLETED, CANCELLED).
- **Ответ 200 OK**: Массив объектов лотов.

### `POST /api/lots`
Создание нового лота (Требуется JWT токен Продавца).
- **Тело запроса**:
  ```json
  {
    "title": "Винтажные часы 1980 года",
    "description": "Редкие механические часы в идеальном состоянии",
    "starting_price": 5000.0,
    "min_bid_increment": 500.0,
    "duration_hours": 24
  }
  ```

### `GET /api/lots/{lot_id}`
Получение детальной информации о лоте и истории его ставок.

---

## 4. Ставки и Доменные правила (`/api/lots/{lot_id}/bids`)

### `POST /api/lots/{lot_id}/bids`
Сделать ставку на лот (Требуется JWT токен).
- **Тело запроса**:
  ```json
  {
    "amount": 6000.0
  }
  ```
- **Правила валидации (Ошибки 400 Bad Request)**:
  - *Ограничение 1*: Ставка продавца на свой лот -> `400: "Продавец не может делать ставки на собственный лот"`
  - *Ограничение 2*: Маленький размер ставки -> `400: "Ставка должна быть не менее {current_price + min_increment}"`
  - *Ограничение 3*: Истекший аукцион -> `400: "Аукцион завершен, ставки не принимаются"`

---

## 5. Отчеты по доходам и продажам (`/api/reports`)

### `GET /api/reports/sales`
Получение реестра состоявшихся продаж и доходов торговой площадки.

## LR3: категории лотов

- `POST /api/lots` принимает необязательное поле `category`: `art`, `antiques`, `electronics`, `other` (по умолчанию `other`). Неизвестные значения получают HTTP 422.
- `GET /api/lots?category=art` возвращает лоты выбранной категории; существующая фильтрация по `status` сохраняется.
- `GET /api/lots/{id}` и ответы создания лота содержат поле `category`.
- Схема создаётся и обновляется Alembic, а не неявно в момент старта Uvicorn.
