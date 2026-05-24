from datetime import datetime
from pydantic import BaseModel, Field

from modules.users.schemas import UserPublic


class AudioCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    artist: str | None = None
    url: str
    duration: int | None = None


class AudioOut(BaseModel):
    id: int
    title: str
    artist: str | None
    url: str
    duration: int | None
    original_user_id: int | None

    class Config:
        from_attributes = True


class ReelCreate(BaseModel):
    video_url: str
    cover_url: str | None = None
    caption: str | None = Field(default=None, max_length=2200)
    audio_id: int | None = None
    duration: int | None = None


class ReelOut(BaseModel):
    id: int
    user: UserPublic
    video_url: str
    cover_url: str | None
    caption: str | None
    audio: AudioOut | None
    duration: int | None
    views_count: int
    likes_count: int = 0
    comments_count: int = 0
    is_liked: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class ReelList(BaseModel):
    items: list[ReelOut]
    total: int
