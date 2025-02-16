from loguru import logger
from tools.message import format_user_info
from bot.settings import bot, redis_chats
from users.models import User
from users.schemas import UserSchema
from config import settings

async def send_in_chat(user: User):
    lead_info = UserSchema(
        telegram_id=user.telegram_id,
        chat_id=user.chat_id,
        first_name=user.first_name,
        last_name=user.last_name,
        username=user.username,
        parent_name=user.parent_name,
        child_name=user.child_name,
        child_age=user.child_age,
        city=user.city,
        phone=user.phone,
    )
    lead_message_text = format_user_info(lead_info)
    lead_message = await bot.send_message(
        chat_id=settings.BOT.CHANNEL_ID, text=lead_message_text
    )
    return lead_info, lead_message_text, lead_message

async def send_in_chats(user: User):
    lead_info = UserSchema(
        telegram_id=user.telegram_id,
        chat_id=user.chat_id,
        first_name=user.first_name,
        last_name=user.last_name,
        username=user.username,
        parent_name=user.parent_name,
        child_name=user.child_name,
        child_age=user.child_age,
        city=user.city,
        phone=user.phone,
    )
    lead_message_text = format_user_info(lead_info)
    lead_message = await bot.send_message(
        chat_id=settings.BOT.CHANNEL_ID, text=lead_message_text
    )
    try:
        city_chat = await redis_chats.get(str(user.city).lower())
        if city_chat:
            city_chat = city_chat.decode('utf-8')
            logger.info(f"Forward to {str(user.city).lower()}  ID {city_chat}")
            await bot.forward_message(chat_id=city_chat, from_chat_id=settings.BOT.CHANNEL_ID, message_id=lead_message.message_id)
    except Exception as e:
        logger.exception(str(e))
    return lead_info, lead_message_text, lead_message