from users.schemas import UserSchema


def format_user_info(user: UserSchema) -> str:
    """Форматирует информацию о пользователе для Telegram-канала."""

    output = "Информация о пользователе:\n\n"
    output += f"ID: {user.telegram_id}\n"
    if user.username:
        output += f"Username: @{user.username}\n"
    if user.first_name or user.last_name:
        output += f"Имя: {user.first_name or ''} {user.last_name or ''}\n"
    if user.parent_name:
        output += f"Родитель: {user.parent_name}\n"
    if user.child_name:
        output += f"Ребенок: {user.child_name}\n"
    if user.child_age:
        output += f"Возраст: {user.child_age or ''}\n"
    if user.city:
        output += f"Город: {user.city}\n"
    if user.phone:
        output += f"Телефон: {user.phone}\n"

    return output
