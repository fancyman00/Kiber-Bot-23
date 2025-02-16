from celery import Celery
from loguru import logger
from redis import Redis
from config import settings

redis2 = Redis.from_url(f"redis://{settings.REDIS.USER}:{settings.REDIS.PASS}@{settings.REDIS.HOST}:{settings.REDIS.PORT}/2")
redis2.flushdb()
redis3 = Redis.from_url(f"redis://{settings.REDIS.USER}:{settings.REDIS.PASS}@{settings.REDIS.HOST}:{settings.REDIS.PORT}/3")
redis3.flushdb()
redis2.close()
redis3.close()

logger.add("celery.log", rotation="10 MB", retention="7 days", level="DEBUG")

celery_app = Celery(
    broker=f"redis://{settings.REDIS.USER}:{settings.REDIS.PASS}@{settings.REDIS.HOST}:{settings.REDIS.PORT}/2",      
    backend=f"redis://{settings.REDIS.USER}:{settings.REDIS.PASS}@{settings.REDIS.HOST}:{settings.REDIS.PORT}/3",      
    include=['bot.test', 'bot.bot']
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
)
