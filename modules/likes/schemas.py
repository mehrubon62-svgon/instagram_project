from pydantic import BaseModel

from modules.users.schemas import UserPublic


class LikeResponse(BaseModel):
    detail: str
    likes_count: int
    is_liked: bool


class LikeUserList(BaseModel):
    items: list[UserPublic]
    total: int
