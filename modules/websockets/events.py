"""Helpers for sending typed WebSocket messages.

Event format:
{
    "event": "<event_name>",
    "data": {...}
}
"""
from __future__ import annotations

from typing import Any

from modules.websockets.manager import manager


async def _send(user_id: int, event: str, data: dict[str, Any]) -> None:
    await manager.send_to_user(user_id, {"event": event, "data": data})


# ---- Chat events ----

async def push_new_message(recipient_id: int, sender_id: int, message: dict) -> None:
    await _send(recipient_id, "message:new", {"message": message})


async def push_message_read(
    recipient_id: int, chat_id: int, message_ids: list[int], by_user_id: int
) -> None:
    await _send(
        recipient_id,
        "message:read",
        {"chat_id": chat_id, "message_ids": message_ids, "by_user_id": by_user_id},
    )


async def push_message_deleted(recipient_id: int, chat_id: int, message_id: int) -> None:
    await _send(
        recipient_id, "message:deleted", {"chat_id": chat_id, "message_id": message_id}
    )


async def push_typing(recipient_id: int, chat_id: int, by_user_id: int, is_typing: bool) -> None:
    await _send(
        recipient_id,
        "chat:typing",
        {"chat_id": chat_id, "user_id": by_user_id, "is_typing": is_typing},
    )


async def push_chat_updated(user_id: int, chat_id: int) -> None:
    await _send(user_id, "chat:updated", {"chat_id": chat_id})


async def push_presence(user_ids: list[int], target_user_id: int, online: bool) -> None:
    for uid in user_ids:
        await _send(uid, "user:presence", {"user_id": target_user_id, "online": online})


# ---- Social events ----

async def push_notification(user_id: int, notification: dict) -> None:
    await _send(user_id, "notification:new", {"notification": notification})


async def push_post_liked(
    recipient_id: int, post_id: int, by_user_id: int, likes_count: int
) -> None:
    await _send(
        recipient_id,
        "post:liked",
        {"post_id": post_id, "by_user_id": by_user_id, "likes_count": likes_count},
    )


async def push_post_commented(
    recipient_id: int, post_id: int, comment: dict
) -> None:
    await _send(
        recipient_id, "post:commented", {"post_id": post_id, "comment": comment}
    )


async def push_new_follower(recipient_id: int, follower: dict, status: str) -> None:
    await _send(
        recipient_id, "follow:new", {"follower": follower, "status": status}
    )


async def push_follow_accepted(recipient_id: int, user: dict) -> None:
    await _send(recipient_id, "follow:accepted", {"user": user})



# ---- Convenience: load actor and push a notification ----

PUSH_TITLES = {
    "like": "{actor} liked your post",
    "comment": "{actor} commented on your post",
    "follow": "{actor} started following you",
    "follow_request": "{actor} requested to follow you",
    "mention": "{actor} mentioned you",
    "message": "{actor} sent you a message",
    "tag": "{actor} tagged you in a photo",
    "story_view": "{actor} viewed your story",
    "reel_like": "{actor} liked your reel",
}


def _push_url_for(notif) -> str:
    t = notif.target_type
    if t == "post":
        return f"/posts/{notif.target_id}"
    if t == "user":
        return f"/profile/{notif.target_id}"
    if t == "chat":
        return f"/chats/{notif.target_id}"
    if t == "comment":
        return f"/posts/{notif.target_id}"
    return "/notifications"


async def push_notification_for(db, notif) -> None:
    """Loads the actor from the DB and sends notification:new to the recipient + a web push."""
    if notif is None:
        return
    from models import User
    from modules.notifications.crud import serialize_notification
    from modules.push.service import push_to_user as send_web_push

    actor = db.query(User).filter(User.id == notif.actor_id).first()
    if actor is None:
        return

    payload = serialize_notification(notif, actor)
    # WebSocket — instant live update
    await push_notification(notif.recipient_id, payload)

    # Web Push — covers the case when the tab is closed
    title_template = PUSH_TITLES.get(notif.type.value, "New activity")
    title = title_template.format(actor=actor.username)
    push_payload = {
        "title": title,
        "body": "",
        "icon": actor.avatar_url or "/favicon.svg",
        "tag": f"notif-{notif.type.value}-{notif.target_type}-{notif.target_id}",
        "url": _push_url_for(notif),
    }
    try:
        await send_web_push(notif.recipient_id, push_payload)
    except Exception:
        # web push isn't critical — don't break the main flow
        pass
