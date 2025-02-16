import re

def is_valid_phone(phone: str) -> bool:
    """Проверяет, является ли строка валидным номером телефона."""
    pattern = re.compile(r"^\+?\d{10,15}$")  # Разрешает номера от 10 до 15 цифр, с `+` в начале
    return bool(pattern.match(phone))
