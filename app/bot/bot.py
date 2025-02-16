from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.exceptions import (
    TelegramUnauthorizedError,
    TelegramNotFound,
    TelegramConflictError,
    TelegramEntityTooLarge,
)
from loguru import logger
from bot.admin import add_city_from_file
from bot.handler import admin_handler, start_handler, user_handler
from config import settings
from aiogram.filters import Command
from aiogram import F

from bot.settings import dp, bot, channels_id, task_manager


@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    await start_handler(message=message)


async def restart_handler(message: Message):
    await bot.send_message(message.chat.id, "/start")

@dp.message(Command("add_city_file"), F.content_type == "document")
async def handle_add_file(message: Message):
    text = await add_city_from_file(message)
    await bot.send_messabge(message.chat.id, text)
    
@dp.message()
async def message(message: Message) -> None:
    if (
        message.chat.id == settings.BOT.CHANNEL_ID
        or str(message.chat.id) in channels_id
    ):
        return
    if message.chat.id == settings.BOT.ADMIN_CHANNEL_ID:
        await admin_handler(message=message)
        return
    if message.text is None:
        logger.warning(
            f"Получено сообщение с None текстом: {message.from_user.id} {message.from_user.username}"
        )
        return
    if message.text == "Начать заново":
        await command_start_handler(message)
        return
    if len(message.text) > 30:
        await message.answer("Слишком много символов...")
        return
    if task_manager.is_task_running(message.from_user.id):
        await message.answer("Видео уже обрабатывается, пожалуйста, подождите.")
        return
    try:
        await user_handler(message=message)
    except TelegramUnauthorizedError:
        logger.warning(f"Ошибка с токеном бота.")
    except TelegramNotFound:
        logger.warning(f"Чат не найден: {message.chat.id}")
    except TelegramConflictError:
        logger.warning(f"Бот используется другим приложением.")
    except TelegramEntityTooLarge:
        logger.warning(f"Файл слишком большой.")
    except Exception as e:
        logger.exception(f"Произошла ошибка: {e}")


async def start_bot():
    logger.info("Бот запущен")
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.exception(f"Ошибка в работе бота: {e}")
    finally:
        logger.info("Бот остановлен")


async def stop_bot():
    logger.info("Остановка бота...")
    await bot.close()
    logger.info("Бот остановлен")
