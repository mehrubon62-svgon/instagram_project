from datetime import datetime
from pydantic import BaseModel, Field

from models import MessageContentType, ChatType, ChatRole
from modules.users.schemas import UserPublic


class SharedPostPreview(BaseModel):
    id: int
    author: UserPublic
    caption: str | None = None
    cover_url: str | None = None


class SharedReelPreview(BaseModel):
    id: int
    user: UserPublic
    caption: str | None = None
    video_url: str
    cover_url: str | None = None


class MessageCreate(BaseModel):
    text: str | None = Field(default=None, max_length=4000)
    media_url: str | None = None
    reply_to_id: int | None = None
    content_type: MessageContentType = MessageContentType.text
    file_name: str | None = None
    file_size: int | None = None
    voice_duration: int | None = None


class MessageOut(BaseModel):
    id: int
    chat_id: int
    sender: UserPublic
    content_type: MessageContentType = MessageContentType.text
    text: str | None
    media_url: str | None
    file_name: str | None = None
    file_size: int | None = None
    voice_duration: int | None = None
    reply_to_id: int | None
    is_read: bool
    is_deleted: bool
    created_at: datetime
    shared_post: SharedPostPreview | None = None
    shared_reel: SharedReelPreview | None = None

    class Config:
        from_attributes = True


class MessageList(BaseModel):
    items: list[MessageOut]
    total: int


class ParticipantOut(BaseModel):
    user: UserPublic
    role: ChatRole
    joined_at: datetime
    is_muted: bool

    class Config:
        from_attributes = True


class ChatOut(BaseModel):
    id: int
    type: ChatType
    name: str | None = None
    avatar_url: str | None = None
    owner_id: int | None = None

    # For direct chats this is the peer; for groups, all participants are listed
    peer: UserPublic | None = None  # only set for direct chats
    participants: list[ParticipantOut] = []
    participants_count: int = 0

    last_message: MessageOut | None = None
    unread_count: int = 0
    last_message_at: datetime


class ChatList(BaseModel):
    items: list[ChatOut]
    total: int


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    member_ids: list[int] = Field(default_factory=list, max_length=255)


class GroupUpdate(BaseModel):
    name: str | None = None
    avatar_url: str | None = None


class AddMembers(BaseModel):
    member_ids: list[int] = Field(min_length=1, max_length=50)


class SetRole(BaseModel):
    role: ChatRole


class ReactionToggle(BaseModel):
    emoji: str = Field(min_length=1, max_length=20)


class ReactionEntry(BaseModel):
    emoji: str
    user: UserPublic


class ReactionsList(BaseModel):
    items: list[ReactionEntry]
    total: int
