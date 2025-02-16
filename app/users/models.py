from sqlalchemy.orm import Mapped, mapped_column
from dao.database import Base


class User(Base):
    telegram_id: Mapped[int] = mapped_column(unique=True)
    chat_id: Mapped[int] = mapped_column(default=None, nullable=True)
    first_name: Mapped[str] = mapped_column(default=None, nullable=True)
    last_name: Mapped[str] = mapped_column(default=None, nullable=True)
    username: Mapped[str] = mapped_column(default=None, nullable=True)
    parent_name: Mapped[str] = mapped_column(default=None, nullable=True)
    child_name: Mapped[str] = mapped_column(default=None, nullable=True)
    child_age: Mapped[str] = mapped_column(default=None, nullable=True)
    city: Mapped[str] = mapped_column(default=None, nullable=True)
    phone: Mapped[str] = mapped_column(default=None, nullable=True)
    is_received: Mapped[bool] = mapped_column(default=False, nullable=True)
    def __repr__(self):
        return f"{self.__class__.__name__}(id={self.id})"
