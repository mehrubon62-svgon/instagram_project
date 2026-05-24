from pydantic import BaseModel, Field

from modules.users.schemas import UserPublic


class ReactionToggleIn(BaseModel):
    emoji: str = Field(min_length=1, max_length=20)


class ReactionEntry(BaseModel):
    emoji: str
    user: UserPublic


class ReactionsList(BaseModel):
    items: list[ReactionEntry]
    total: int
    my_emoji: str | None = None
    by_emoji: dict[str, int] = {}
