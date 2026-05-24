from sqlalchemy.orm import Session

from models import Notification, NotificationType, User


def create_notification(
    db: Session,
    recipient_id: int,
    actor_id: int,
    type: NotificationType,
    target_id: int | None = None,
    target_type: str | None = None,
) -> Notification | None:
    if recipient_id == actor_id:
        return None
    notif = Notification(
        recipient_id=recipient_id,
        actor_id=actor_id,
        type=type,
        target_id=target_id,
        target_type=target_type,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif


def serialize_notification(notif: Notification, actor: User) -> dict:
    return {
        "id": notif.id,
        "type": notif.type.value,
        "actor": {
            "id": actor.id,
            "username": actor.username,
            "full_name": actor.full_name,
            "avatar_url": actor.avatar_url,
        },
        "target_id": notif.target_id,
        "target_type": notif.target_type,
        "is_read": notif.is_read,
        "created_at": notif.created_at.isoformat(),
    }


def list_notifications(db: Session, user_id: int, limit: int = 30, offset: int = 0):
    q = (
        db.query(Notification)
        .filter(Notification.recipient_id == user_id)
        .order_by(Notification.created_at.desc())
    )
    total = q.count()
    unread = (
        db.query(Notification)
        .filter(
            Notification.recipient_id == user_id, Notification.is_read.is_(False)
        )
        .count()
    )
    items = q.offset(offset).limit(limit).all()

    actor_ids = {n.actor_id for n in items}
    actors_map = {
        u.id: u for u in db.query(User).filter(User.id.in_(actor_ids)).all()
    }
    return items, total, unread, actors_map


def mark_as_read(db: Session, user_id: int, notification_id: int) -> bool:
    notif = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.recipient_id == user_id,
        )
        .first()
    )
    if not notif:
        return False
    notif.is_read = True
    db.commit()
    return True


def mark_all_as_read(db: Session, user_id: int) -> int:
    rows = (
        db.query(Notification)
        .filter(
            Notification.recipient_id == user_id, Notification.is_read.is_(False)
        )
        .update({"is_read": True})
    )
    db.commit()
    return rows
