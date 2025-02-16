from loguru import logger
from users.schemas import UserSchema
from dao.base import BaseDAO
from users.models import User
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession


class UserDAO(BaseDAO):
    model = User
    
    @classmethod
    async def resend_task(cls, xlsx_file, session: AsyncSession):
        df = pd.read_excel(xlsx_file)
        data = df.to_dict(orient="records")
        count = 0
        for item in data:
            telegram_id = item["telegram_id"]
            user_filter = {"telegram_id": telegram_id}
            user = await cls.find_one_or_none(
                session=session, filters=user_filter
            )
            if user:
                continue
            cleaned_item = {k: None if pd.isna(v) else v for k, v in item.items()}
            lead_info = UserSchema(
                telegram_id=cleaned_item["telegram_id"],
                first_name=cleaned_item["first_name"],
                last_name=cleaned_item["last_name"],
                username=cleaned_item["username"],
                parent_name=cleaned_item["parent_name"],
                child_name=cleaned_item["child_name"],
                child_age=cleaned_item["child_age"],
                city=cleaned_item["city"],
                phone=cleaned_item["phone"],
                is_received=False,
            )
            await UserDAO.upsert(
                session=session,
                unique_fields=["telegram_id"],
                values=lead_info,
            )
            count += 1
        logger.info(f"{count}")