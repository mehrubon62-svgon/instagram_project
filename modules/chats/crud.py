from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from models import (
    Chat,
    ChatParticipant,
    ChatType,
    ChatRole,
    Message,
    MessageContentType,
    Follow,
    FollowStatus,
    User,
)


# ---- Mutual follow (для direct-чатов) ----

def are_mutual_followers(db: Session, user_a: int, user_b: int) -> bool:
    if user_a == user_b:
        return False
    a_to_b = (
        db.query(Follow)
        .filter(
            Follow.follower_id == user_a,
            Follow.following_id == user_b,
            Follow.status == FollowStatus.accepted,
        )
        .first()
    )
    if not a_to_b:
        return False
    b_to_a = (
        db.query(Follow)
        .filter(
            Follow.follower_id == user_b,
            Follow.following_id == user_a,
            Follow.status == FollowStatus.accepted,
        )
        .first()
    )
    return b_to_a is not None


# ---- Direct chats ----

def get_direct_chat(db: Session, user_a: int, user_b: int) -> Chat | None:
    """Найти существующий direct-чат между двумя юзерами."""
    return (
        db.query(Chat)
        .join(ChatParticipant, ChatParticipant.chat_id == Chat.id)
        .filter(Chat.type == ChatType.direct, ChatParticipant.user_id.in_([user_a, user_b]))
        .group_by(Chat.id)
        .having(_count_distinct_participants_in([user_a, user_b]) == 2)
        .first()
    )


def _count_distinct_participants_in(ids):
    from sqlalchemy import func, distinct
    return func.count(distinct(ChatParticipant.user_id))


def get_or_create_direct_chat(db: Session, user_a: int, user_b: int) -> Chat:
    chat = get_direct_chat(db, user_a, user_b)
    if chat:
        return chat
    chat = Chat(type=ChatType.direct)
    db.add(chat)
    db.flush()
    db.add(ChatParticipant(chat_id=chat.id, user_id=user_a, role=ChatRole.member))
    db.add(ChatParticipant(chat_id=chat.id, user_id=user_b, role=ChatRole.member))
    db.commit()
    db.refresh(chat)
    return chat


# ---- Group chats ----

def create_group_chat(
    db: Session, owner_id: int, name: str, member_ids: list[int]
) -> Chat:
    chat = Chat(type=ChatType.group, name=name, owner_id=owner_id)
    db.add(chat)
    db.flush()
    db.add(ChatParticipant(chat_id=chat.id, user_id=owner_id, role=ChatRole.owner))
    for uid in member_ids:
        if uid == owner_id:
            continue
        db.add(ChatParticipant(chat_id=chat.id, user_id=uid, role=ChatRole.member))
    db.commit()
    db.refresh(chat)
    return chat


def update_group(
    db: Session,
    chat: Chat,
    name: str | None = None,
    avatar_url: str | None = None,
) -> Chat:
    if name is not None:
        chat.name = name
    if avatar_url is not None:
        chat.avatar_url = avatar_url
    db.commit()
    db.refresh(chat)
    return chat


def add_participant(db: Session, chat: Chat, user_id: int, role: ChatRole = ChatRole.member) -> ChatParticipant | None:
    existing = (
        db.query(ChatParticipant)
        .filter(ChatParticipant.chat_id == chat.id, ChatParticipant.user_id == user_id)
        .first()
    )
    if existing:
        return None
    p = ChatParticipant(chat_id=chat.id, user_id=user_id, role=role)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def remove_participant(db: Session, chat: Chat, user_id: int) -> bool:
    p = (
        db.query(ChatParticipant)
        .filter(ChatParticipant.chat_id == chat.id, ChatParticipant.user_id == user_id)
        .first()
    )
    if not p:
        return False
    db.delete(p)
    db.commit()
    return True


def set_role(db: Session, chat: Chat, user_id: int, role: ChatRole) -> bool:
    p = (
        db.query(ChatParticipant)
        .filter(ChatParticipant.chat_id == chat.id, ChatParticipant.user_id == user_id)
        .first()
    )
    if not p:
        return False
    p.role = role
    db.commit()
    return True


# ---- Common ----

def get_chat(db: Session, chat_id: int) -> Chat | None:
    return (
        db.query(Chat)
        .options(
            selectinload(Chat.participants).selectinload(ChatParticipant.user),
            selectinload(Chat.owner),
        )
        .filter(Chat.id == chat_id)
        .first()
    )


def get_participant(db: Session, chat_id: int, user_id: int) -> ChatParticipant | None:
    return (
        db.query(ChatParticipant)
        .filter(ChatParticipant.chat_id == chat_id, ChatParticipant.user_id == user_id)
        .first()
    )


def is_chat_participant(chat: Chat, user_id: int) -> bool:
    return any(p.user_id == user_id for p in chat.participants)


def list_participant_ids(chat: Chat) -> list[int]:
    return [p.user_id for p in chat.participants]


def list_user_chats(db: Session, user_id: int, limit: int = 50, offset: int = 0):
    q = (
        db.query(Chat)
        .join(ChatParticipant, ChatParticipant.chat_id == Chat.id)
        .options(
            selectinload(Chat.participants).selectinload(ChatParticipant.user),
            selectinload(Chat.owner),
        )
        .filter(ChatParticipant.user_id == user_id)
        .order_by(Chat.last_message_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def last_message(db: Session, chat_id: int) -> Message | None:
    from models import Post, Reel
    return (
        db.query(Message)
        .options(
            selectinload(Message.sender),
            selectinload(Message.shared_post).selectinload(Post.author),
            selectinload(Message.shared_post).selectinload(Post.media),
            selectinload(Message.shared_reel).selectinload(Reel.user),
        )
        .filter(Message.chat_id == chat_id, Message.is_deleted.is_(False))
        .order_by(Message.created_at.desc())
        .first()
    )


def unread_count(db: Session, chat_id: int, user_id: int) -> int:
    p = get_participant(db, chat_id, user_id)
    if not p:
        return 0
    last_id = p.last_read_message_id or 0
    return (
        db.query(Message)
        .filter(
            Message.chat_id == chat_id,
            Message.id > last_id,
            Message.sender_id != user_id,
            Message.is_deleted.is_(False),
        )
        .count()
    )


def total_unread_for_user(db: Session, user_id: int) -> int:
    chats, _ = list_user_chats(db, user_id, limit=1000)
    return sum(unread_count(db, c.id, user_id) for c in chats)


def create_message(
    db: Session,
    chat: Chat,
    sender_id: int,
    text: str | None,
    media_url: str | None = None,
    reply_to_id: int | None = None,
    content_type=None,
    file_name: str | None = None,
    file_size: int | None = None,
    voice_duration: int | None = None,
    shared_post_id: int | None = None,
    shared_reel_id: int | None = None,
) -> Message:
    msg = Message(
        chat_id=chat.id,
        sender_id=sender_id,
        text=text,
        media_url=media_url,
        reply_to_id=reply_to_id,
        content_type=content_type or MessageContentType.text,
        file_name=file_name,
        file_size=file_size,
        voice_duration=voice_duration,
        shared_post_id=shared_post_id,
        shared_reel_id=shared_reel_id,
    )
    db.add(msg)
    chat.last_message_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(msg)
    db.refresh(msg, attribute_names=["sender"])
    return msg


def get_message(db: Session, message_id: int) -> Message | None:
    from models import Post, Reel
    return (
        db.query(Message)
        .options(
            selectinload(Message.sender),
            selectinload(Message.shared_post).selectinload(Post.author),
            selectinload(Message.shared_post).selectinload(Post.media),
            selectinload(Message.shared_reel).selectinload(Reel.user),
        )
        .filter(Message.id == message_id)
        .first()
    )


def list_messages(
    db: Session, chat_id: int, limit: int = 50, before_id: int | None = None
):
    from models import Post, Reel

    q = (
        db.query(Message)
        .options(
            selectinload(Message.sender),
            selectinload(Message.shared_post).selectinload(Post.author),
            selectinload(Message.shared_post).selectinload(Post.media),
            selectinload(Message.shared_reel).selectinload(Reel.user),
        )
        .filter(Message.chat_id == chat_id, Message.is_deleted.is_(False))
    )
    if before_id is not None:
        q = q.filter(Message.id < before_id)
    items = q.order_by(Message.created_at.desc()).limit(limit).all()
    items.reverse()
    return items


def mark_chat_read(db: Session, chat_id: int, user_id: int) -> list[int]:
    """Помечает входящие как прочитанные для конкретного юзера. Возвращает их ID."""
    p = get_participant(db, chat_id, user_id)
    if not p:
        return []

    last_id = p.last_read_message_id or 0
    msgs = (
        db.query(Message)
        .filter(
            Message.chat_id == chat_id,
            Message.id > last_id,
            Message.sender_id != user_id,
            Message.is_deleted.is_(False),
        )
        .order_by(Message.id.asc())
        .all()
    )
    if not msgs:
        return []

    p.last_read_message_id = msgs[-1].id
    db.commit()
    return [m.id for m in msgs]


def soft_delete_message(db: Session, msg: Message) -> None:
    msg.is_deleted = True
    msg.text = None
    msg.media_url = None
    db.commit()


# ---- Message reactions ----

from models import MessageReaction


def toggle_reaction(
    db: Session, message_id: int, user_id: int, emoji: str
) -> tuple[bool, list]:
    existing = (
        db.query(MessageReaction)
        .filter(
            MessageReaction.message_id == message_id,
            MessageReaction.user_id == user_id,
            MessageReaction.emoji == emoji,
        )
        .first()
    )
    if existing:
        db.delete(existing)
        active = False
    else:
        db.add(MessageReaction(message_id=message_id, user_id=user_id, emoji=emoji))
        active = True
    db.commit()
    items = list_reactions(db, message_id)
    return active, items


def list_reactions(db: Session, message_id: int):
    return (
        db.query(MessageReaction, User)
        .join(User, User.id == MessageReaction.user_id)
        .filter(MessageReaction.message_id == message_id)
        .order_by(MessageReaction.created_at.desc())
        .all()
    )
