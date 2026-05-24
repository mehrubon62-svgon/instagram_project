from pydantic import BaseModel, Field

from modules.users.schemas import UserPublic


class PhotoTagCreate(BaseModel):
    user_id: int
    x: int | None = Field(default=None, ge=0, le=100)
    y: int | None = Field(default=None, ge=0, le=100)


class PhotoTagOut(BaseModel):
    id: int
    media_id: int
    user: UserPublic
    x: int | None
    y: int | None

    class Config:
        from_attributes = True
