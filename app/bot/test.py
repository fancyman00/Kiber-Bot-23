import asyncio
from loguru import logger
from bot.video import video
from bot.bot import bot
from users.schemas import UserSchema
from config import settings
from dao.session_maker import session_manager

from tools.message import format_user_info
from users.dao import UserDAO

from redis import asyncio as aioredis
from worker import celery_app

ids = [1022568086]

redis_video = aioredis.Redis(
    host=settings.REDIS.HOST,
    port=settings.REDIS.PORT,
    username=settings.REDIS.USER,
    password=settings.REDIS.PASS,
    db=1,
)


async def task():
    for id in ids:
        for i in range(500):
            async with session_manager.create_session() as session:
                user = await UserDAO.find_one_or_none(
                    session=session, filters={"telegram_id": id}
                )
            if not user:
                logger.info("no user")
            lead_info = UserSchema(
                telegram_id=id,
                chat_id=id,
                first_name="test",
                last_name="test",
                username="test",
                parent_name="test",
                child_name=f"q{i}",
                child_age="test",
                city="test",
                phone="test",
            )
            lead_message_text = format_user_info(lead_info)
            try:
                lead_message = await bot.send_message(
                    chat_id=settings.BOT.CHANNEL_ID, text=lead_message_text
                )
            except Exception as e:
                logger.exception(str(e))
            video_task_test.delay(
                id,
                {"telegram_id": id},
                f"q{i}",
                lead_message.message_id,
                lead_message_text,
            )


@celery_app.task(ignore_result=True, max_retries=2, default_retry_delay=900)
def video_task_test(
    chat_id: int | str,
    user_filter: dict,
    name: str,
    lead_message_id: int,
    lead_message_text: str,
):
    try:
        # Пытаемся получить текущий цикл событий
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError as e:
            logger.warning("Цикл событий не существует, создаем новый.")
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        # Проверяем, закрыт ли цикл событий
        if loop.is_closed():
            logger.warning("Цикл событий закрыт, создаем новый.")
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        # Запускаем асинхронную функцию в цикле событий
        loop.run_until_complete(
            video(chat_id, user_filter, name, lead_message_id, lead_message_text)
        )
    except Exception as e:
        logger.exception(f"Ошибка в задаче video_task_test: {e}")
    finally:
        # Не закрываем цикл событий, чтобы Celery мог его переиспользовать
        pass
