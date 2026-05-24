from datetime import datetime
from pydantic import BaseModel, Field

from models import MediaType, StoryAudience
from modules.users.schemas import UserPublic


class StoryCreate(BaseModel):
    media_url: str
    type: MediaType = MediaType.image
    caption: str | None = Field(default=None, max_length=500)
    audience: StoryAudience = StoryAudience.public


class StoryOut(BaseModel):
    id: int
    user: UserPublic
    media_url: str
    type: MediaType
    caption: str | None
    audience: StoryAudience
    created_at: datetime
    expires_at: datetime
    views_count: int = 0
    is_viewed: bool = False

    class Config:
        from_attributes = True


class UserStoriesGroup(BaseModel):
    user: UserPublic
    stories: list[StoryOut]
    has_unviewed: bool


class StoryFeed(BaseModel):
    items: list[UserStoriesGroup]


class StoryViewer(BaseModel):
    user: UserPublic
    viewed_at: datetime


class StoryViewersList(BaseModel):
    items: list[StoryViewer]
    total: int


class HighlightCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    cover_url: str | None = None
    story_ids: list[int] = Field(default_factory=list)


class HighlightUpdate(BaseModel):
    title: str | None = None
    cover_url: str | None = None
    story_ids: list[int] | None = None


class HighlightOut(BaseModel):
    id: int
    title: str
    cover_url: str | None
    stories: list[StoryOut]

    class Config:
        from_attributes = True
