import re
from urllib.parse import urlparse

from django.core.exceptions import ValidationError

PHONE_RE = re.compile(r"^(?:8|\+7)\d{10}$")


def validate_github_url(value):
    """Проверяет, что значение - корректная ссылка на github.com.

    Пустое значение допустимо.

    Args:
        value (str): Проверяемая ссылка.

    Raises:
        ValidationError: Если ссылка некорректна или ведёт не на GitHub.
    """
    if not value:
        return
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or not host:
        raise ValidationError("Введите корректную ссылку.")
    if host not in ("github.com", "www.github.com"):
        raise ValidationError("Ссылка должна вести на GitHub (github.com).")


def normalize_phone(value):
    """Проверяет формат телефона и приводит его к виду +7XXXXXXXXXX.

    Args:
        value (str): Телефон в формате 8XXXXXXXXXX или +7XXXXXXXXXX.

    Returns:
        str: Номер в формате +7XXXXXXXXXX.

    Raises:
        ValidationError: Если номер не соответствует допустимому формату.
    """
    value = (value or "").strip()
    if not PHONE_RE.match(value):
        raise ValidationError(
            "Номер телефона должен быть в формате 8XXXXXXXXXX или +7XXXXXXXXXX."
        )
    if value.startswith("8"):
        value = "+7" + value[1:]
    return value
