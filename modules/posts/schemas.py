from datetime import datetime
from pydantic import BaseModel, Field, field_validator

from models import MediaType
from modules.users.schemas import UserPublic


class MediaIn(BaseModel):
    url: str
    type: MediaType = MediaType.image
    order: int = 0
    width: int | None = None
    height: int | None = None


class MediaOut(BaseModel):
    id: int
    url: str
    type: MediaType
    order: int
    width: int | None = None
    height: int | None = None

    class Config:
        from_attributes = True


class PostCreate(BaseModel):
    caption: str | None = Field(default=None, max_length=2200)
    location: str | None = None
    comments_disabled: bool = False
    hide_likes: bool = False
    is_draft: bool = False
    # media accepts EITHER a list of URL strings OR full MediaIn objects.
    # Example: ["/img/1.jpg", "/img/2.jpg"] — the shortest form.
    media: list[str | MediaIn] = Field(
        default_factory=list,
        max_length=10,
        description='List of URL strings or objects. Example: ["/img/1.jpg", "/img/2.jpg"]',
    )

    @field_validator("media", mode="before")
    @classmethod
    def normalize_media(cls, v):
        """Convert plain strings into MediaIn objects with defaults."""
        if not v:
            return []
        out = []
        for i, item in enumerate(v):
            if isinstance(item, str):
                out.append({"url": item, "type": "image", "order": i})
            else:
                out.append(item)
        return out


class PostUpdate(BaseModel):
    caption: str | None = None
    location: str | None = None
    comments_disabled: bool | None = None
    hide_likes: bool | None = None
    is_archived: bool | None = None


class PostOut(BaseModel):
    id: int
    author: UserPublic
    caption: str | None
    location: str | None
    comments_disabled: bool
    hide_likes: bool
    is_archived: bool
    is_pinned: bool = False
    is_draft: bool = False
    is_repost: bool = False
    repost_of_id: int | None = None
    created_at: datetime
    media: list[MediaOut]
    hashtags: list[str] = []
    likes_count: int = 0
    comments_count: int = 0
    saves_count: int = 0
    reposts_count: int = 0
    is_liked: bool = False

    class Config:
        from_attributes = True


class PostList(BaseModel):
    items: list[PostOut]
    total: int
