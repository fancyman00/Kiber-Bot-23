from aiogram.types import Message
from loguru import logger
from bot.admin import add_city, help
from tools.valid import is_valid_phone
from users.models import User
from bot.task import add_user_to_sheet, video_task
from bot.tools import send_in_chats
from users.schemas import UserSchema
from bot.settings import bot, channels_id, task_manager, keyboard, admin_keyboard
from users.dao import UserDAO
from dao.session_maker import session_manager
from config import settings


async def admin_handler(message: Message):
    if message.text == "/help":
        text = await help()
        await message.answer(text=text, reply_markup=admin_keyboard)
    elif message.text.startswith("/add_city "):
        message_text = message.text[len("/add_city "):].strip()
        text = await add_city(message=message_text)
        await message.answer(text="Чат успешно добавлен", reply_markup=admin_keyboard)

async def user_handler(message: Message):
    update_field = None
    response_message = None
    send_video = None
    user_filter = {"telegram_id": message.from_user.id}
    async with session_manager.create_session() as session:
        user: User = await UserDAO.find_one_or_none(
            session=session, filters=user_filter
        )
    if not user:
        return
    if not user.parent_name:
        update_field = "parent_name"
        response_message = "Отлично! А как зовут Вашего ребенка?"
    elif not user.child_name:
        update_field = "child_name"
        response_message = "Сколько лет Вашему ребенку?"
    elif not user.child_age:
        update_field = "child_age"
        response_message = "А в каком городе вы проживаете?"
    elif not user.city:
        update_field = "city"
        response_message = "Осталось совсем немного и видеопоздравление будет у Вас. Введите свой номер телефона и мы отправим Вам готовое видео."
    elif not user.phone:
        if is_valid_phone(message.text):
            update_field = "phone"
            response_message = "Отлично, в ближайшее время Вы получите поздравление от Деда Мороза и Стива!"
            send_video = True
        else:
            await message.answer("Пожалуйста, введите корректный номер телефона в формате +79991234567 или 89991234567.")
            return 
    if update_field and response_message:
        await message.answer(response_message)
        async with session_manager.create_session() as session:
            async with session_manager.transaction(session=session):
                await UserDAO.update(
                    session=session,
                    filters=user_filter,
                    values=UserSchema(**user_filter, **{update_field: message.text}),
                )
    if send_video:
        async with session_manager.create_session() as session:
            user = await UserDAO.find_one_or_none(session=session, filters=user_filter)
        if not user:
            logger.error("Не был найден пользователь перед отправкой видео.")
            return
        lead_info, lead_message_text, lead_message = await send_in_chats(user)
        name = str(user.child_name).lower()
        # add_user_to_sheet.delay(user.to_dict())
        logger.info("video_task DELAY")
        video_task.delay(
            lead_info.chat_id,
            {"telegram_id": lead_info.telegram_id},
            name,
            lead_message.message_id,
            lead_message_text,
        )


async def restart_handler(message: Message):
    await bot.send_message(message.chat.id, "/start")


async def start_handler(message: Message):
    if (
        message.chat.id == settings.BOT.CHANNEL_ID
        or str(message.chat.id) in channels_id
    ):
        return
    if task_manager.is_task_running(message.from_user.id):
        await message.answer("Видео уже обрабатывается, пожалуйста, подождите.")
        return
    user = UserSchema(
        telegram_id=message.from_user.id,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        username=message.from_user.username,
        chat_id=message.chat.id,
        is_received=False,
    )
    async with session_manager.create_session() as session:
        async with session_manager.transaction(session=session):
            await UserDAO.upsert(
                session=session,
                unique_fields=["telegram_id"],
                values=user,
            )
    await message.answer(
        "Привет!🎅🏼 Я виртуальный Дед Мороз и готовлю видеопоздравление от себя и Стива из Майнкрафт для Вашего ребенка. Давайте познакомимся. Как Вас зовут?",
        reply_markup=keyboard,
    )

async def lost_video_task():
    try:
        async with session_manager.create_session() as session:
            users = await UserDAO.find_all(
                session=session, filters={"is_received": False}
            )
        if not users:
            return
        count = 0
        for user in users:
            if user.child_name and user.phone:
                lead_info = UserSchema(
                    telegram_id=user.telegram_id,
                    first_name=user.first_name,
                    chat_id=user.chat_id,
                    last_name=user.last_name,
                    username=user.username,
                    parent_name=user.parent_name,
                    child_name=user.child_name,
                    child_age=user.child_age,
                    city=user.city,
                    phone=user.phone,
                )
                name = str(user.child_name).lower()
                video_task.delay(
                    lead_info.chat_id or lead_info.telegram_id,
                    {"telegram_id": lead_info.telegram_id},
                    name,
                )
                count += 1
        if count != 0:
            await bot.send_message(
                chat_id=settings.BOT.CHANNEL_ID,
                text=f"⏱️Отправлено {count} видео пользователям, которые не смогли получить его сразу.",
            )
        logger.info(f"Отправлено {count} утраченных видео")
    except Exception as e:
        logger.error(str(e))
