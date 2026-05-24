from datetime import datetime
from pydantic import BaseModel, Field


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    cover_url: str | None = None


class CollectionUpdate(BaseModel):
    name: str | None = None
    cover_url: str | None = None


class CollectionOut(BaseModel):
    id: int
    name: str
    cover_url: str | None
    saves_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class SaveCreate(BaseModel):
    post_id: int
    collection_id: int | None = None


class SaveResponse(BaseModel):
    detail: str
    is_saved: bool


class MoveToCollection(BaseModel):
    collection_id: int | None = None
