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

    SQLite не сохраняет timezone-информацию в DateTime так же,
    как полноценные серверные СУБД. Поэтому даты, сохраняемые
    и сравниваемые через SQLite, хранятся как naive UTC.
    """
    return utc_now().replace(tzinfo=None)