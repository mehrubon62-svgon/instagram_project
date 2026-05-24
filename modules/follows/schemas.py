from pydantic import BaseModel

from modules.users.schemas import UserPublic


class FollowResponse(BaseModel):
    detail: str
    status: str  # "accepted" | "pending"


class FollowList(BaseModel):
    items: list[UserPublic]
    total: int


class FollowRequestItem(BaseModel):
    follow_id: int
    user: UserPublic

    class Config:
        from_attributes = True
