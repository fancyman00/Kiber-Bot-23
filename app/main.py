import asyncio
from bot.handler import lost_video_task
from bot.bot import start_bot
from tools.scheduler import get_scheduler
from loguru import logger
from redis import asyncio as aioredis
from config import settings

logger.add("bot.log", rotation="10 MB", retention="7 days", level="DEBUG")

redis_video = aioredis.Redis(
    host=settings.REDIS.HOST,
    port=settings.REDIS.PORT,
    username=settings.REDIS.USER,
    password=settings.REDIS.PASS,
    db=1,
)



async def init_scheduler():
    scheduler = get_scheduler()
    scheduler.add_job(lost_video_task, "interval", hours=4)
    scheduler.start()


async def app():
    await asyncio.gather(start_bot(), init_scheduler())


if __name__ == "__main__":
    asyncio.run(app())
