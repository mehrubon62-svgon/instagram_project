import re

from sqlalchemy.orm import Session

from models import Mention, User, NotificationType
from modules.notifications.crud import create_notification


MENTION_RE = re.compile(r"@([a-zA-Z0-9_\.]{3,50})")


def extract_usernames(text: str | None) -> list[str]:
    if not text:
        return []
    seen = set()
    out: list[str] = []
    for u in MENTION_RE.findall(text):
        low = u.lower()
        if low not in seen:
            seen.add(low)
            out.append(low)
    return out


def process_mentions(
    db: Session,
    text: str | None,
    source_type: str,
    source_id: int,
    actor_id: int,
) -> list[int]:
    """Создаёт записи Mention и notification для каждого упомянутого юзера. Возвращает их IDs."""
    usernames = extract_usernames(text)
    if not usernames:
        return []
    found_users = (
        db.query(User).filter(User.username.in_(usernames), User.is_active.is_(True)).all()
    )
    notified: list[int] = []
    for u in found_users:
        if u.id == actor_id:
            continue
        # Avoid дубликата записи Mention
        existing = (
            db.query(Mention)
            .filter(
                Mention.source_type == source_type,
                Mention.source_id == source_id,
                Mention.mentioned_user_id == u.id,
            )
            .first()
        )
        if not existing:
            db.add(
                Mention(
                    source_type=source_type,
                    source_id=source_id,
                    mentioned_user_id=u.id,
                )
            )
        create_notification(
            db,
            recipient_id=u.id,
            actor_id=actor_id,
            type=NotificationType.mention,
            target_id=source_id,
            target_type=source_type,
        )
        notified.append(u.id)
    db.commit()
    return notified


def list_mentions_of_user(db: Session, user_id: int, limit: int = 50, offset: int = 0):
    q = (
        db.query(Mention)
        .filter(Mention.mentioned_user_id == user_id)
        .order_by(Mention.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total
