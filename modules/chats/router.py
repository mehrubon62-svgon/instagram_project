from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from models import (
    get_db,
    User,
    NotificationType,
    MessageContentType,
    ChatType,
    ChatRole,
)
from dependencies import get_current_user
from modules.users.crud import get_user_by_id
from modules.chats.schemas import (
    ChatOut,
    ChatList,
    ParticipantOut,
    MessageCreate,
    MessageOut,
    MessageList,
    GroupCreate,
    GroupUpdate,
    AddMembers,
    SetRole,
    ReactionToggle,
    ReactionEntry,
    ReactionsList,
    SharedPostPreview,
    SharedReelPreview,
)
from modules.chats.crud import (
    are_mutual_followers,
    get_or_create_direct_chat,
    create_group_chat,
    update_group,
    add_participant,
    remove_participant,
    set_role,
    get_chat,
    get_participant,
    is_chat_participant,
    list_participant_ids,
    list_user_chats,
    last_message,
    unread_count,
    create_message,
    get_message,
    list_messages,
    mark_chat_read,
    soft_delete_message,
    toggle_reaction,
    list_reactions,
)
from modules.notifications.crud import create_notification
from modules.websockets.manager import manager
from modules.websockets.events import (
    push_new_message,
    push_message_read,
    push_chat_updated,
    push_notification_for,
)


router = APIRouter(prefix="/chats", tags=["Chats"])


# ===== helpers =====

def _serialize_message(msg) -> MessageOut:
    shared_post = None
    if msg.shared_post is not None:
        sp = msg.shared_post
        cover = sp.media[0].url if sp.media else None
        shared_post = SharedPostPreview(
            id=sp.id,
            author=sp.author,
            caption=sp.caption,
            cover_url=cover,
        )
    shared_reel = None
    if msg.shared_reel is not None:
        sr = msg.shared_reel
        shared_reel = SharedReelPreview(
            id=sr.id,
            user=sr.user,
            caption=sr.caption,
            video_url=sr.video_url,
            cover_url=sr.cover_url,
        )

    return MessageOut(
        id=msg.id,
        chat_id=msg.chat_id,
        sender=msg.sender,
        content_type=msg.content_type,
        text=msg.text,
        media_url=msg.media_url,
        file_name=msg.file_name,
        file_size=msg.file_size,
        voice_duration=msg.voice_duration,
        reply_to_id=msg.reply_to_id,
        is_read=msg.is_read,
        is_deleted=msg.is_deleted,
        created_at=msg.created_at,
        shared_post=shared_post,
        shared_reel=shared_reel,
    )


def _serialize_chat(db: Session, chat, current_user_id: int) -> ChatOut:
    last = last_message(db, chat.id)
    participants = [
        ParticipantOut(
            user=p.user,
            role=p.role,
            joined_at=p.joined_at,
            is_muted=p.is_muted,
        )
        for p in chat.participants
    ]
    peer = None
    if chat.type == ChatType.direct:
        for p in chat.participants:
            if p.user_id != current_user_id:
                peer = p.user
                break

    return ChatOut(
        id=chat.id,
        type=chat.type,
        name=chat.name,
        avatar_url=chat.avatar_url,
        owner_id=chat.owner_id,
        peer=peer,
        participants=participants,
        participants_count=len(participants),
        last_message=_serialize_message(last) if last else None,
        unread_count=unread_count(db, chat.id, current_user_id),
        last_message_at=chat.last_message_at,
    )


async def _broadcast_message(chat, payload: dict, exclude_user_id: int | None = None) -> None:
    """Broadcast message:new to all participants except the sender."""
    for pid in list_participant_ids(chat):
        if pid == exclude_user_id:
            continue
        await push_new_message(pid, exclude_user_id or 0, payload)
        await push_chat_updated(pid, chat.id)


# ===== Chats listing & direct =====

@router.get("", response_model=ChatList)
def my_chats(
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = list_user_chats(db, current_user.id, limit, offset)
    return ChatList(
        items=[_serialize_chat(db, c, current_user.id) for c in items],
        total=total,
    )


@router.post("/with/{user_id}", response_model=ChatOut)
def open_direct_chat(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Open or create a direct chat. Mutual follow is required."""
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot chat with yourself")
    peer = get_user_by_id(db, user_id)
    if not peer or not peer.is_active:
        raise HTTPException(status_code=404, detail="User not found")
    if not are_mutual_followers(db, current_user.id, user_id):
        raise HTTPException(
            status_code=403,
            detail="You can chat only with users who follow you back",
        )
    chat = get_or_create_direct_chat(db, current_user.id, user_id)
    chat = get_chat(db, chat.id)
    return _serialize_chat(db, chat, current_user.id)


# ===== Group chats =====

@router.post("/groups", response_model=ChatOut, status_code=201)
def create_group(
    data: GroupCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a group chat. Members can be added at creation time."""
    # All provided user_ids must exist and be active
    for uid in data.member_ids:
        if uid == current_user.id:
            continue
        u = get_user_by_id(db, uid)
        if not u or not u.is_active:
            raise HTTPException(status_code=400, detail=f"User {uid} not found")

    chat = create_group_chat(db, current_user.id, data.name, data.member_ids)
    chat = get_chat(db, chat.id)
    return _serialize_chat(db, chat, current_user.id)


@router.put("/{chat_id}", response_model=ChatOut)
def edit_group(
    chat_id: int,
    data: GroupUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = get_chat(db, chat_id)
    if not chat or chat.type != ChatType.group:
        raise HTTPException(status_code=404, detail="Group not found")
    p = get_participant(db, chat.id, current_user.id)
    if not p or p.role not in (ChatRole.owner, ChatRole.admin):
        raise HTTPException(status_code=403, detail="Only owner/admin can edit")
    update_group(db, chat, name=data.name, avatar_url=data.avatar_url)
    return _serialize_chat(db, chat, current_user.id)


@router.post("/{chat_id}/members", response_model=ChatOut)
def add_members(
    chat_id: int,
    data: AddMembers,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = get_chat(db, chat_id)
    if not chat or chat.type != ChatType.group:
        raise HTTPException(status_code=404, detail="Group not found")
    p = get_participant(db, chat.id, current_user.id)
    if not p or p.role not in (ChatRole.owner, ChatRole.admin):
        raise HTTPException(status_code=403, detail="Only owner/admin can add members")
    for uid in data.member_ids:
        u = get_user_by_id(db, uid)
        if u and u.is_active:
            add_participant(db, chat, uid)
    chat = get_chat(db, chat.id)
    return _serialize_chat(db, chat, current_user.id)


@router.delete("/{chat_id}/members/{user_id}")
def kick_member(
    chat_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = get_chat(db, chat_id)
    if not chat or chat.type != ChatType.group:
        raise HTTPException(status_code=404, detail="Group not found")
    p = get_participant(db, chat.id, current_user.id)
    target = get_participant(db, chat.id, user_id)
    if not p or not target:
        raise HTTPException(status_code=404, detail="Participant not found")

    # The owner cannot be kicked
    if target.role == ChatRole.owner:
        raise HTTPException(status_code=403, detail="Cannot kick owner")
    # Only owner/admin can kick; an admin cannot kick another admin
    if p.role == ChatRole.member:
        raise HTTPException(status_code=403, detail="No permission")
    if p.role == ChatRole.admin and target.role == ChatRole.admin:
        raise HTTPException(status_code=403, detail="Admin cannot kick admin")

    remove_participant(db, chat, user_id)
    return {"detail": "Removed"}


@router.post("/{chat_id}/members/{user_id}/role")
def change_role(
    chat_id: int,
    user_id: int,
    data: SetRole,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = get_chat(db, chat_id)
    if not chat or chat.type != ChatType.group:
        raise HTTPException(status_code=404, detail="Group not found")
    p = get_participant(db, chat.id, current_user.id)
    if not p or p.role != ChatRole.owner:
        raise HTTPException(status_code=403, detail="Only owner can change roles")
    if data.role == ChatRole.owner:
        raise HTTPException(status_code=400, detail="Use /transfer for ownership")
    set_role(db, chat, user_id, data.role)
    return {"detail": "Role updated"}


@router.post("/{chat_id}/leave")
def leave_group(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = get_chat(db, chat_id)
    if not chat or chat.type != ChatType.group:
        raise HTTPException(status_code=404, detail="Group not found")
    p = get_participant(db, chat.id, current_user.id)
    if not p:
        raise HTTPException(status_code=404, detail="Not a member")
    if p.role == ChatRole.owner:
        raise HTTPException(
            status_code=400,
            detail="Owner cannot leave. Transfer ownership or delete the group.",
        )
    remove_participant(db, chat, current_user.id)
    return {"detail": "Left the group"}


@router.delete("/{chat_id}")
def delete_group(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = get_chat(db, chat_id)
    if not chat or chat.type != ChatType.group:
        raise HTTPException(status_code=404, detail="Group not found")
    p = get_participant(db, chat.id, current_user.id)
    if not p or p.role != ChatRole.owner:
        raise HTTPException(status_code=403, detail="Only owner can delete the group")
    db.delete(chat)
    db.commit()
    return {"detail": "Group deleted"}


# ===== Common chat ops =====

@router.get("/{chat_id}", response_model=ChatOut)
def chat_info(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = get_chat(db, chat_id)
    if not chat or not is_chat_participant(chat, current_user.id):
        raise HTTPException(status_code=404, detail="Chat not found")
    return _serialize_chat(db, chat, current_user.id)


@router.get("/{chat_id}/messages", response_model=MessageList)
def chat_messages(
    chat_id: int,
    limit: int = Query(50, le=100),
    before_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = get_chat(db, chat_id)
    if not chat or not is_chat_participant(chat, current_user.id):
        raise HTTPException(status_code=404, detail="Chat not found")
    items = list_messages(db, chat_id, limit, before_id)
    return MessageList(items=[_serialize_message(m) for m in items], total=len(items))


@router.post("/{chat_id}/messages", response_model=MessageOut, status_code=201)
async def send_message(
    chat_id: int,
    data: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not (data.text or data.media_url):
        raise HTTPException(status_code=400, detail="Message must contain text or media")

    chat = get_chat(db, chat_id)
    if not chat or not is_chat_participant(chat, current_user.id):
        raise HTTPException(status_code=404, detail="Chat not found")

    # For direct chats — verify mutual follow
    if chat.type == ChatType.direct:
        peer_ids = [pid for pid in list_participant_ids(chat) if pid != current_user.id]
        if peer_ids and not are_mutual_followers(db, current_user.id, peer_ids[0]):
            raise HTTPException(status_code=403, detail="Mutual follow required")

    if data.reply_to_id is not None:
        parent = get_message(db, data.reply_to_id)
        if not parent or parent.chat_id != chat.id:
            raise HTTPException(status_code=400, detail="Invalid reply target")

    msg = create_message(
        db,
        chat=chat,
        sender_id=current_user.id,
        text=data.text,
        media_url=data.media_url,
        reply_to_id=data.reply_to_id,
        content_type=data.content_type,
        file_name=data.file_name,
        file_size=data.file_size,
        voice_duration=data.voice_duration,
    )

    payload = _serialize_message(msg).model_dump(mode="json")
    await _broadcast_message(chat, payload, exclude_user_id=current_user.id)
    await push_chat_updated(current_user.id, chat.id)

    # Notify everyone except the sender
    for pid in list_participant_ids(chat):
        if pid == current_user.id:
            continue
        notif = create_notification(
            db,
            recipient_id=pid,
            actor_id=current_user.id,
            type=NotificationType.message,
            target_id=chat.id,
            target_type="chat",
        )
        await push_notification_for(db, notif)

    return _serialize_message(msg)


@router.post("/{chat_id}/messages/upload", response_model=MessageOut, status_code=201)
async def upload_message_file(
    chat_id: int,
    file: UploadFile = File(...),
    content_type: MessageContentType = Form(MessageContentType.file),
    voice_duration: int | None = Form(None),
    reply_to_id: int | None = Form(None),
    text: str | None = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a file or voice message into the chat."""
    import os, uuid
    from modules.media.router import _ensure_media_dir, MAX_SIZE_MB

    chat = get_chat(db, chat_id)
    if not chat or not is_chat_participant(chat, current_user.id):
        raise HTTPException(status_code=404, detail="Chat not found")

    if chat.type == ChatType.direct:
        peer_ids = [pid for pid in list_participant_ids(chat) if pid != current_user.id]
        if peer_ids and not are_mutual_followers(db, current_user.id, peer_ids[0]):
            raise HTTPException(status_code=403, detail="Mutual follow required")

    body = await file.read()
    if len(body) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File exceeds {MAX_SIZE_MB} MB")

    media_dir = _ensure_media_dir()
    ext = os.path.splitext(file.filename or "")[1].lower() or ""
    unique = f"{uuid.uuid4().hex}{ext}"
    with (media_dir / unique).open("wb") as out:
        out.write(body)

    msg = create_message(
        db,
        chat=chat,
        sender_id=current_user.id,
        text=text,
        media_url=f"/media-files/{unique}",
        reply_to_id=reply_to_id,
        content_type=content_type,
        file_name=file.filename,
        file_size=len(body),
        voice_duration=voice_duration,
    )

    payload = _serialize_message(msg).model_dump(mode="json")
    await _broadcast_message(chat, payload, exclude_user_id=current_user.id)
    await push_chat_updated(current_user.id, chat.id)

    for pid in list_participant_ids(chat):
        if pid == current_user.id:
            continue
        notif = create_notification(
            db,
            recipient_id=pid,
            actor_id=current_user.id,
            type=NotificationType.message,
            target_id=chat.id,
            target_type="chat",
        )
        await push_notification_for(db, notif)

    return _serialize_message(msg)


@router.post("/{chat_id}/read")
async def read_chat(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = get_chat(db, chat_id)
    if not chat or not is_chat_participant(chat, current_user.id):
        raise HTTPException(status_code=404, detail="Chat not found")

    ids = mark_chat_read(db, chat.id, current_user.id)
    if ids:
        # notify the senders that messages were read
        for pid in list_participant_ids(chat):
            if pid == current_user.id:
                continue
            await push_message_read(pid, chat.id, ids, by_user_id=current_user.id)
    return {"detail": "Marked as read", "updated": len(ids)}


@router.delete("/messages/{message_id}")
async def delete_message(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    msg = get_message(db, message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    if msg.sender_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your message")

    chat = get_chat(db, msg.chat_id)
    soft_delete_message(db, msg)

    from modules.websockets.events import push_message_deleted

    for pid in list_participant_ids(chat):
        await push_message_deleted(pid, chat.id, msg.id)
    return {"detail": "Message deleted"}


# ===== Reactions =====

@router.post("/messages/{message_id}/reactions", response_model=ReactionsList)
async def react_to_message(
    message_id: int,
    data: ReactionToggle,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    msg = get_message(db, message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    chat = get_chat(db, msg.chat_id)
    if not chat or not is_chat_participant(chat, current_user.id):
        raise HTTPException(status_code=404, detail="Chat not found")

    _, rows = toggle_reaction(db, message_id, current_user.id, data.emoji)
    items = [ReactionEntry(emoji=r.emoji, user=u) for r, u in rows]

    from modules.websockets.events import _send

    for pid in list_participant_ids(chat):
        if pid == current_user.id:
            continue
        await _send(
            pid,
            "message:reaction",
            {
                "chat_id": chat.id,
                "message_id": message_id,
                "by_user_id": current_user.id,
                "reactions": [{"emoji": r.emoji, "user_id": u.id} for r, u in rows],
            },
        )
    return ReactionsList(items=items, total=len(items))


@router.get("/messages/{message_id}/reactions", response_model=ReactionsList)
def get_reactions(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    msg = get_message(db, message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    chat = get_chat(db, msg.chat_id)
    if not chat or not is_chat_participant(chat, current_user.id):
        raise HTTPException(status_code=404, detail="Chat not found")
    rows = list_reactions(db, message_id)
    items = [ReactionEntry(emoji=r.emoji, user=u) for r, u in rows]
    return ReactionsList(items=items, total=len(items))



# ===== Share post / reel to chats =====

from pydantic import BaseModel as _BM


class ShareTargets(_BM):
    chat_ids: list[int] = []
    user_ids: list[int] = []  # if a direct chat isn't open yet — we'll open one
    text: str | None = None  # optional accompanying caption


class ShareResult(_BM):
    sent: list[int]  # chat_ids the message was sent to


async def _do_share(
    db: Session,
    sender: User,
    targets: ShareTargets,
    *,
    post_id: int | None = None,
    reel_id: int | None = None,
) -> ShareResult:
    from modules.chats.crud import (
        get_or_create_direct_chat,
        get_chat,
        is_chat_participant,
        list_participant_ids,
        are_mutual_followers,
    )

    sent: list[int] = []
    chats: list[tuple[int, "any"]] = []

    # Resolve chats by id
    for cid in targets.chat_ids:
        chat = get_chat(db, cid)
        if chat and is_chat_participant(chat, sender.id):
            chats.append((cid, chat))

    # Resolve users — open a direct chat if one doesn't exist yet
    for uid in targets.user_ids:
        if uid == sender.id:
            continue
        if not are_mutual_followers(db, sender.id, uid):
            continue
        chat = get_or_create_direct_chat(db, sender.id, uid)
        chats.append((chat.id, chat))

    for chat_id, chat in chats:
        msg = create_message(
            db,
            chat=chat,
            sender_id=sender.id,
            text=targets.text,
            content_type=(
                MessageContentType.post if post_id else MessageContentType.reel
            ),
            shared_post_id=post_id,
            shared_reel_id=reel_id,
        )
        # Reload shared_* for the inline preview
        from sqlalchemy.orm import selectinload
        from models import Message as _M, Post as _P, Media as _Med

        msg = (
            db.query(_M)
            .options(
                selectinload(_M.sender),
                selectinload(_M.shared_post).selectinload(_P.author),
                selectinload(_M.shared_post).selectinload(_P.media),
                selectinload(_M.shared_reel),
            )
            .filter(_M.id == msg.id)
            .first()
        )

        notif = create_notification(
            db,
            recipient_id=(
                # for direct chats — the peer; for groups — skip, not needed
                next(
                    (pid for pid in list_participant_ids(chat) if pid != sender.id),
                    None,
                )
                if chat.type.value == "direct"
                else None
            ),
            actor_id=sender.id,
            type=NotificationType.message,
            target_id=chat.id,
            target_type="chat",
        ) if chat.type.value == "direct" else None

        payload = _serialize_message(msg).model_dump(mode="json")
        await _broadcast_message(chat, payload, exclude_user_id=sender.id)
        await push_chat_updated(sender.id, chat.id)
        if notif:
            await push_notification_for(db, notif)

        sent.append(chat_id)

    return ShareResult(sent=sent)


@router.post("/share/post/{post_id}", response_model=ShareResult)
async def share_post_to_chats(
    post_id: int,
    targets: ShareTargets,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from modules.posts.crud import get_post
    p = get_post(db, post_id)
    if not p or p.is_archived or p.is_draft:
        raise HTTPException(status_code=404, detail="Post not found")
    return await _do_share(db, current_user, targets, post_id=post_id)


@router.post("/share/reel/{reel_id}", response_model=ShareResult)
async def share_reel_to_chats(
    reel_id: int,
    targets: ShareTargets,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from modules.reels.crud import get_reel
    r = get_reel(db, reel_id)
    if not r:
        raise HTTPException(status_code=404, detail="Reel not found")
    return await _do_share(db, current_user, targets, reel_id=reel_id)
