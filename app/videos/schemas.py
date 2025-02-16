from pydantic import BaseModel


class VideoSchema(BaseModel):
    name: str
    filename: str
    file_id: str