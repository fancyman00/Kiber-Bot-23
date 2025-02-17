import asyncio
import os
import time
import uuid
from redis import asyncio as aioredis
from loguru import logger

from tools.elevenlabs import process_text_to_speech
from tools.video import overlay_audio
from bot.settings import bot
from users.dao import UserDAO
from users.schemas import UserSchema
from config import BASE_DIR, settings

from dao.session_maker import session_manager
from aiogram.types import FSInputFile

redis_video = aioredis.Redis(
    host=settings.REDIS.HOST,
    port=settings.REDIS.PORT,
    username=settings.REDIS.USER,
    password=settings.REDIS.PASS,
    db=1,
)

async def send_video(chat_id, video):
    for i in range(3):
        try:
            file = await bot.send_video(
                chat_id=chat_id,
                video=video,
                caption="Вот Ваше новогоднее видеопоздравление! С Новым 2025 годом! Новогодние помощники Деда Мороза свяжутся с вами, чтобы направить подарок - золотой билет KIBERone.",
                width=1920,
                height=1080,
                request_timeout=1200,
            )
            return file
        except Exception as e:
            logger.error(f"Ошибка при загрузке файла {i+1}/3")
            logger.error(str(e))
            await asyncio.sleep(10)

async def video(
    chat_id,
    user_filter,
    name: str,
    lead_message_id: int = None,
    lead_message_text: str = None,
):
    try:
        id = await redis_video.get(name)
        if id:
            try:
                await send_video(chat_id=chat_id, video=id)
            except Exception as e:
                logger.exception(f"Ошибка при получении файла из КЭША {id} {name}")
                id = None
        if not id:
            filename = await create_video(name)
            logger.info("Загрузка файла.")
            start_time = time.perf_counter()
            file = await send_video(chat_id=chat_id, video=FSInputFile(filename))
            os.remove(filename)
            if not file:
                return
            id = file.video.file_id
            end_time = time.perf_counter()
            elapsed_time = end_time - start_time
            logger.info(f"Время выполнения upload_file: {elapsed_time:.6f} секунд")
            try:
                await redis_video.set(name, id)
            except Exception as e:
                logger.error(str(e))
        await bot.send_document(chat_id=chat_id, document=FSInputFile(f"{BASE_DIR}/app/assets/doc/doc.pdf"))
        if id:
            async with session_manager.create_session() as session:
                async with session_manager.transaction(session=session):
                    await UserDAO.update(
                        session=session,
                        filters=user_filter,
                        values=UserSchema(**user_filter, **{"is_received": True}),
                    )
            if lead_message_id and lead_message_text:
                await bot.edit_message_text(
                    chat_id=settings.BOT.CHANNEL_ID,
                    text=f"{lead_message_text}\nВидео отправлено пользователю✅",
                    message_id=lead_message_id,
                )
    except Exception as e:
        logger.error(str(e))


async def create_video(name: str) -> str:
    filename = f"{BASE_DIR}/app/assets/video/{uuid.uuid4()}.mp4"

    logger.info("Генерация имени.")
    start_time = time.perf_counter()
    data = await process_text_to_speech(name)
    end_time = time.perf_counter()
    elapsed_time = end_time - start_time
    logger.info(f"Время выполнения process_text_to_speech: {elapsed_time:.6f} секунд")
    await overlay_audio(
        f"{BASE_DIR}/app/assets/video/no_audio.mp4",
        f"{BASE_DIR}/app/assets/audio/source.mp3",
        data,
        filename,
        name
    )
    return filename
