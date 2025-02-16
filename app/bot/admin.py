from tools.redis import setup
from config import BASE_DIR
from bot.settings import bot
from bot.settings import redis_chats
from aiogram.types import Message

async def help():
    return "Для добавления чата города введите /add_city город: id. Напрмиер /add_city Воронеж: -12338575234\nДля добавления чатов из файла введите /add_city_file с прикрепленным файлом"

async def add_city(message: str):
    city, id = message.split(": ")
    await redis_chats.set(city.lower(), id)

async def add_city_from_file(message: Message):
    document = message.document
    file_id = document.file_id
    file_name = document.file_name

    # Download the file
    file = await bot.get_file(file_id)
    await bot.download_file(file.file_path, f"{BASE_DIR}/app/assets/doc/buf.xlsx")
    setup(f"{BASE_DIR}/app/assets/doc/buf.xlsx")
    return "Чаты успешно добавлены"
    

