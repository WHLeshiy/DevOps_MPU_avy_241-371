# Схема базы данных — Система Аукционов

База данных проекта основана на реляционной модели и использует **PostgreSQL**. Доступ к БД выполняется через SQLAlchemy ORM, а строка подключения передаётся приложению через переменную окружения `DATABASE_URL`.

---

## 📊 ER-Диаграмма (Mermaid)

```mermaid
erDiagram
    USERS ||--o{ LOTS : "выставляет (seller)"
    USERS ||--o{ BIDS : "делает ставку (bidder)"
    USERS ||--o{ SALES : "покупает / продает"
    LOTS ||--o{ BIDS : "содержит ставки"
    LOTS ||--|| SALES : "завершается продажей"

    USERS {
        int id PK
        string email UK
        string password_hash
        string full_name
        string role
        float balance
        datetime created_at
    }

    LOTS {
        int id PK
        string title
        string description
        float starting_price
        float current_price
        float min_bid_increment
        string status
        int seller_id FK
        datetime start_time
        datetime end_time
        datetime created_at
    }

    BIDS {
        int id PK
        int lot_id FK
        int bidder_id FK
        float amount
        datetime created_at
    }

    SALES {
        int id PK
        int lot_id FK
        int buyer_id FK
        int seller_id FK
        float final_price
        datetime closed_at
    }
```

---

## 📋 Описание таблиц

### 1. Таблица `users` (Пользователи)
- `id` (INTEGER, PK, Autoincrement) — Уникальный идентификатор.
- `email` (VARCHAR(255), UNIQUE, NOT NULL) — Электронная почта (логин).
- `password_hash` (VARCHAR(255), NOT NULL) — Хеш пароля (Bcrypt/PBKDF2).
- `full_name` (VARCHAR(255)) — ФИО пользователя.
- `role` (VARCHAR(50), NOT NULL) — Роль: `seller`, `buyer`, `admin`.
- `balance` (FLOAT, DEFAULT 10000.0) — Виртуальный баланс.
- `created_at` (DATETIME) — Дата регистрации.

### 2. Таблица `lots` (Аукционные лоты)
- `id` (INTEGER, PK, Autoincrement) — Идентификатор лота.
- `title` (VARCHAR(255), NOT NULL) — Название лота.
- `description` (TEXT) — Описание товара.
- `starting_price` (FLOAT, NOT NULL) — Начальная цена.
- `current_price` (FLOAT, NOT NULL) — Текущая выигрышная цена.
- `min_bid_increment` (FLOAT, NOT NULL) — Минимальный шаг повышения ставки.
- `status` (VARCHAR(50), DEFAULT 'ACTIVE') — Статус: `ACTIVE`, `COMPLETED`, `CANCELLED`.
- `seller_id` (INTEGER, FK -> `users.id`) — Идентификатор продавца.
- `start_time` (DATETIME) — Время начала торгов.
- `end_time` (DATETIME) — Время окончания торгов.

### 3. Таблица `bids` (Ставки)
- `id` (INTEGER, PK, Autoincrement) — Идентификатор ставки.
- `lot_id` (INTEGER, FK -> `lots.id`) — Идентификатор лота.
- `bidder_id` (INTEGER, FK -> `users.id`) — Идентификатор покупателя.
- `amount` (FLOAT, NOT NULL) — Сумма ставки.
- `created_at` (DATETIME) — Время размещения ставки.

### 4. Таблица `sales` (Факты продаж и доходы)
- `id` (INTEGER, PK, Autoincrement) — Идентификатор сделки.
- `lot_id` (INTEGER, FK -> `lots.id`) — Проданный лот.
- `buyer_id` (INTEGER, FK -> `users.id`) — Покупатель-победитель.
- `seller_id` (INTEGER, FK -> `users.id`) — Продавец.
- `final_price` (FLOAT, NOT NULL) — Итоговая цена продажи.
- `closed_at` (DATETIME) — Время закрытия сделки.


---

## Подключение приложения

Пример строки подключения SQLAlchemy с драйвером psycopg 3:

```text
postgresql+psycopg://auctions_app:PASSWORD@DB_SERVER_IP:5432/auctions
```

Пароль и фактический IP-адрес не хранятся в репозитории. Они задаются в локальном `.env` или системных переменных окружения. Для автотестов используется отдельная база `auctions_test`.

## LR3: новая схема и миграции

В `lots` добавлено поле `category VARCHAR(50) NOT NULL DEFAULT 'other'`, индекс `ix_lots_category`.
Допустимые значения на уровне API: `art`, `antiques`, `electronics`, `other`.
Миграции: `001_initial` (исходная схема) → `002_lot_category` (поле) → `003_category_not_null` (заполнение существующих строк и ограничение) → `004_category_index` (индекс).
Существующие лоты при переходе получают значение `other`; записи не удаляются.
