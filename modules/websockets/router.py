"""Single WebSocket endpoint /ws for realtime exchange.

Connection:
    ws://host/ws?token=<JWT>

Incoming events:
    {"event": "ping"}
    {"event": "message:send", "data": {"chat_id": 1, "text": "...", "media_url": null, "reply_to_id": null}}
    {"event": "chat:typing", "data": {"chat_id": 1, "is_typing": true}}
    {"event": "chat:read", "data": {"chat_id": 1}}

Outgoing events:
    message:new, message:read, message:deleted, chat:typing, chat:updated,
    user:presence, notification:new, post:liked, post:commented,
    follow:new, follow:accepted, ping/pong
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from models import get_db, NotificationType, ChatType
from modules.websockets.manager import manager
from modules.websockets.auth import authenticate_ws
from modules.websockets.events import (
    push_new_message,
    push_message_read,
    push_typing,
    push_chat_updated,
    push_presence,
    push_notification_for,
)
from modules.chats.crud import (
    get_chat,
    is_chat_participant,
    list_participant_ids,
    are_mutual_followers,
    create_message,
    get_message,
    mark_chat_read,
    list_user_chats,
)
from modules.notifications.crud import create_notification


router = APIRouter(tags=["WebSocket"])


def _serialize_user(user) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "avatar_url": user.avatar_url,
    }


def _serialize_message(msg) -> dict:
    shared_post = None
    if msg.shared_post is not None:
        sp = msg.shared_post
        shared_post = {
            "id": sp.id,
            "author": _serialize_user(sp.author),
            "caption": sp.caption,
            "cover_url": sp.media[0].url if sp.media else None,
        }
    shared_reel = None
    if msg.shared_reel is not None:
        sr = msg.shared_reel
        shared_reel = {
            "id": sr.id,
            "user": _serialize_user(sr.user),
            "caption": sr.caption,
            "video_url": sr.video_url,
            "cover_url": sr.cover_url,
        }
    return {
        "id": msg.id,
        "chat_id": msg.chat_id,
        "sender": _serialize_user(msg.sender),
        "content_type": msg.content_type.value if msg.content_type else "text",
        "text": msg.text,
        "media_url": msg.media_url,
        "file_name": msg.file_name,
        "file_size": msg.file_size,
        "voice_duration": msg.voice_duration,
        "reply_to_id": msg.reply_to_id,
        "is_read": msg.is_read,
        "is_deleted": msg.is_deleted,
        "created_at": msg.created_at.isoformat(),
        "shared_post": shared_post,
        "shared_reel": shared_reel,
    }


def _peer_user_ids(db: Session, user_id: int) -> list[int]:
    """All user_ids that share at least one chat with the current user — for presence."""
    items, _ = list_user_chats(db, user_id, limit=1000)
    out: set[int] = set()
    for c in items:
        for pid in list_participant_ids(c):
            if pid != user_id:
                out.add(pid)
    return list(out)


async def _broadcast_message_to_chat(chat, payload: dict, exclude_user_id: int) -> None:
    for pid in list_participant_ids(chat):
        if pid == exclude_user_id:
            continue
        await push_new_message(pid, exclude_user_id, payload)
        await push_chat_updated(pid, chat.id)


async def _handle_message_send(ws: WebSocket, db: Session, user, data: dict) -> None:
    chat_id = data.get("chat_id")
    text = data.get("text")
    media_url = data.get("media_url")
    reply_to_id = data.get("reply_to_id")

    if not chat_id or not (text or media_url):
        await ws.send_json({"event": "error", "data": {"detail": "Invalid message payload"}})
        return

    chat = get_chat(db, int(chat_id))
    if not chat or not is_chat_participant(chat, user.id):
        await ws.send_json({"event": "error", "data": {"detail": "Chat not found"}})
        return

    # For direct chats — verify mutual follow
    if chat.type == ChatType.direct:
        peer_ids = [pid for pid in list_participant_ids(chat) if pid != user.id]
        if peer_ids and not are_mutual_followers(db, user.id, peer_ids[0]):
            await ws.send_json({"event": "error", "data": {"detail": "Mutual follow required"}})
            return

    if reply_to_id is not None:
        parent = get_message(db, int(reply_to_id))
        if not parent or parent.chat_id != chat.id:
            await ws.send_json({"event": "error", "data": {"detail": "Invalid reply target"}})
            return

    msg = create_message(
        db,
        chat=chat,
        sender_id=user.id,
        text=text,
        media_url=media_url,
        reply_to_id=reply_to_id,
    )

    payload = _serialize_message(msg)

    # ack the sender
    await ws.send_json({"event": "message:sent", "data": {"message": payload}})
    await push_chat_updated(user.id, chat.id)

    # everyone else in the chat — push + notification
    await _broadcast_message_to_chat(chat, payload, exclude_user_id=user.id)

    for pid in list_participant_ids(chat):
        if pid == user.id:
            continue
        notif = create_notification(
            db,
            recipient_id=pid,
            actor_id=user.id,
            type=NotificationType.message,
            target_id=chat.id,
            target_type="chat",
        )
        await push_notification_for(db, notif)


async def _handle_typing(ws: WebSocket, db: Session, user, data: dict) -> None:
    chat_id = data.get("chat_id")
    is_typing = bool(data.get("is_typing", True))
    if not chat_id:
        return
    chat = get_chat(db, int(chat_id))
    if not chat or not is_chat_participant(chat, user.id):
        return
    for pid in list_participant_ids(chat):
        if pid != user.id:
            await push_typing(pid, chat.id, user.id, is_typing)


async def _handle_chat_read(ws: WebSocket, db: Session, user, data: dict) -> None:
    chat_id = data.get("chat_id")
    if not chat_id:
        return
    chat = get_chat(db, int(chat_id))
    if not chat or not is_chat_participant(chat, user.id):
        return
    ids = mark_chat_read(db, chat.id, user.id)
    if ids:
        for pid in list_participant_ids(chat):
            if pid != user.id:
                await push_message_read(pid, chat.id, ids, by_user_id=user.id)


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket, db: Session = Depends(get_db)):
    user = await authenticate_ws(ws, db)
    if not user:
        await ws.close(code=status.WS_1008_POLICY_VIOLATION, reason="Unauthorized")
        return

    await manager.connect(user.id, ws)

    peer_ids = _peer_user_ids(db, user.id)
    await push_presence(peer_ids, user.id, online=True)

    await ws.send_json(
        {"event": "connected", "data": {"user_id": user.id, "username": user.username}}
    )

    try:
        while True:
            payload = await ws.receive_json()
            event = (payload or {}).get("event")
            data = (payload or {}).get("data") or {}

            if event == "ping":
                await ws.send_json({"event": "pong", "data": {}})
            elif event == "message:send":
                await _handle_message_send(ws, db, user, data)
            elif event == "chat:typing":
                await _handle_typing(ws, db, user, data)
            elif event == "chat:read":
                await _handle_chat_read(ws, db, user, data)
            else:
                await ws.send_json(
                    {"event": "error", "data": {"detail": f"Unknown event: {event}"}}
                )
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        await manager.disconnect(user.id, ws)
        if not manager.is_online(user.id):
            await push_presence(peer_ids, user.id, online=False)
