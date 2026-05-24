from datetime import datetime
from pydantic import BaseModel

from models import NotificationType
from modules.users.schemas import UserPublic


class NotificationOut(BaseModel):
    id: int
    type: NotificationType
    actor: UserPublic
    target_id: int | None
    target_type: str | None
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


class NotificationList(BaseModel):
    items: list[NotificationOut]
    total: int
    unread: int
