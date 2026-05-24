from datetime import datetime
from pydantic import BaseModel, Field

from modules.users.schemas import UserPublic


class CommentCreate(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    parent_id: int | None = None


class CommentOut(BaseModel):
    id: int
    text: str
    parent_id: int | None
    author: UserPublic
    created_at: datetime
    likes_count: int = 0
    replies_count: int = 0
    is_liked: bool = False

    class Config:
        from_attributes = True


class CommentList(BaseModel):
    items: list[CommentOut]
    total: int
