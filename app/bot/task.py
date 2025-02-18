import asyncio
from loguru import logger
from bot.video import video
from tools.google import handle_user_task
from config import settings
from redis import asyncio as aioredis
from worker import celery_app
from bot.settings import task_manager

redis_video = aioredis.Redis(
    host=settings.REDIS.HOST,
    port=settings.REDIS.PORT,
    username=settings.REDIS.USER,
    password=settings.REDIS.PASS,
    db=1,
)

@celery_app.task(bind=True, ignore_result=True, max_retries=2, default_retry_delay=900)
def video_task(
    self,
    chat_id: int | str,
    user_filter: dict,
    name: str,
    lead_message_id: int = None,
    lead_message_text: str = None,
):
    try:
        user_id = chat_id  # Или другой уникальный идентификатор пользователя
        # Проверка, существует ли уже запущенная задача для пользователя
        if task_manager.is_task_running(user_id):
            logger.info(
                f"Задача уже запущена для пользователя {user_id}. Пропуск выполнения."
            )
            return
        else:
            # Регистрируем задачу как запущенную
            task_manager.create_task(user_id, self.request.id)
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
        task_manager.remove_task(user_id)


@celery_app.task(bind=True, ignore_result=True, max_retries=2, default_retry_delay=900, rate_limit='55/m')
def add_user_to_sheet(self, user: dict):
    try:
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            # Проверяем, закрыт ли цикл событий
        if loop.is_closed():
            logger.warning("Цикл событий закрыт, создаем новый.")
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        loop.run_until_complete(handle_user_task(user))
    except Exception as e:
        logger.exception(f"Ошибка в задаче add_user_to_sheet: {e}")
    finally:
        if loop and not loop.is_closed():
            loop.close()  # Важно!