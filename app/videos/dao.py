from dao.base import BaseDAO
from videos.models import Video


class VideoDAO(BaseDAO):
    model = Video