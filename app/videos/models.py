from sqlalchemy.orm import Mapped, mapped_column
from dao.database import Base, str_uniq


class Video(Base):
    name: Mapped[str_uniq]
    filename: Mapped[str] = mapped_column(nullable=False)
    file_id: Mapped[str] = mapped_column(nullable=False)

    def __repr__(self):
        return f"{self.__class__.__name__}(id={self.id})"
