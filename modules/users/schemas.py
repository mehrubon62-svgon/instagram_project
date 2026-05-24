from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

from models import GenderEnum, RoleEnum


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str | None = None


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserPublic(BaseModel):
    id: int
    username: str
    full_name: str | None = None
    avatar_url: str | None = None
    bio: str | None = None
    is_private: bool
    is_verified: bool

    class Config:
        from_attributes = True


class UserMe(UserPublic):
    email: str
    phone: str | None = None
    website: str | None = None
    gender: GenderEnum
    role: RoleEnum
    is_active: bool
    created_at: datetime


class UserUpdate(BaseModel):
    full_name: str | None = None
    bio: str | None = None
    website: str | None = None
    phone: str | None = None
    avatar_url: str | None = None
    gender: GenderEnum | None = None
    is_private: bool | None = None


class UserStats(BaseModel):
    posts_count: int
    followers_count: int
    following_count: int


class UserProfileOut(UserPublic):
    stats: UserStats
    is_following: bool = False
    follow_status: str | None = None


class PasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6, max_length=128)
