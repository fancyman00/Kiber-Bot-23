from aiogram import Bot, Dispatcher
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from redis import asyncio as aioredis
from tools.redis import get_all_values
from config import settings

from tools.task_manager import BackgroundTaskManager

bot = Bot(token=settings.BOT.TOKEN)
dp = Dispatcher()

button1 = KeyboardButton(text="Начать заново", callback_data="btn1")
keyboard = ReplyKeyboardMarkup(keyboard=[[button1]])

redis_chats = aioredis.Redis(
    host=settings.REDIS.HOST,
    port=settings.REDIS.PORT,
    username=settings.REDIS.USER,
    password=settings.REDIS.PASS,
    db=5,
)
task_manager = BackgroundTaskManager()

channels_id = get_all_values()

admin_button1 = KeyboardButton(text="/help")
admin_keyboard = ReplyKeyboardMarkup(keyboard=[[admin_button1]])

