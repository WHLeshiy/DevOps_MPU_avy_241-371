import datetime


def utc_now() -> datetime.datetime:
    """
    Возвращает текущее время UTC с timezone-информацией.

    Используется там, где timezone-aware datetime поддерживается напрямую:
    например, в JWT и служебных ответах API.
    """
    return datetime.datetime.now(datetime.UTC)


def utc_now_naive() -> datetime.datetime:
    """
    Возвращает текущее время UTC без tzinfo.

    Функция сохранена для совместимости с существующими SQLAlchemy-моделями,
    если их DateTime-колонки описаны как timestamp without time zone.
    Все такие значения трактуются приложением как UTC.
    """
    return utc_now().replace(tzinfo=None)
