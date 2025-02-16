from typing import Optional
from pydantic import BaseModel


class FetchSchema(BaseModel):
    page: Optional[int] = 1
    page_size: Optional[int] = 10000

class UserSchema(BaseModel):
    telegram_id: int
    first_name: Optional[str] = None
    chat_id: Optional[int] = None
    last_name: Optional[str] = None
    username: Optional[str] = None
    parent_name: Optional[str] = None
    child_name: Optional[str] = None
    child_age: Optional[str] = None
    city: Optional[str] = None
    phone: Optional[str] = None
    is_received: Optional[bool] = False