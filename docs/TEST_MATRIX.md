# Матрица проверок ТЗ (LR3)

Функциональное требование | Тесты | Демонстрация
--- | --- | ---
Регистрация и запрет дублей | `test_auth.py` | `/api/auth/register`
Авторизация, токены JWT | `test_auth.py`, `unit/test_auth_unit.py` | `/api/auth/login`, `/api/auth/me`
Создание лота | `test_lots.py` | `POST /api/lots`
Просмотр/фильтрация лотов | `test_lots.py`, `test_categories.py` | `GET /api/lots`
Запрет ставок продавца | `test_bids.py` | POST /bids -> 400
Минимальная ставка | `test_bids.py`, `unit/test_auction_rules.py` | точная граница разрешена, ниже запрещено
Завершение/отказ истёкших торгов | `test_auction_lifecycle.py` | GET /lots/{id} и POST /bids
Формирование сделки только после завершения | `test_auction_lifecycle.py` | GET /api/reports/sales
Доступность PostgreSQL | `test_health.py` | `/health`
Категории (новая функция LR3) | `test_categories.py` | фильтр и создание категории
Миграции и сохранение данных | `test_migrations.py` | Alembic upgrade пустой/заполненной БД

Порог 40% функциональных требований подтверждается **наличием тестов для каждого перечисленного сценария**; процент покрытия исходных строк дополнительно измеряется pytest-cov. На защите требуется показать полный отчёт, а не только число тестов.
