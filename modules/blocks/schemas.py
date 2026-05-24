from pydantic import BaseModel

from modules.users.schemas import UserPublic


class BlockResponse(BaseModel):
    detail: str
    is_blocked: bool


class BlockedUsersList(BaseModel):
    items: list[UserPublic]
    total: int
