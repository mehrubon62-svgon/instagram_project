from collections import Counter

from sqlalchemy.orm import Session

from models import ContentReaction, ContentReactionType, User


def list_reactions(db: Session, target_type: ContentReactionType, target_id: int):
    return (
        db.query(ContentReaction, User)
        .join(User, User.id == ContentReaction.user_id)
        .filter(
            ContentReaction.target_type == target_type,
            ContentReaction.target_id == target_id,
        )
        .order_by(ContentReaction.created_at.desc())
        .all()
    )


def my_reaction(
    db: Session,
    user_id: int,
    target_type: ContentReactionType,
    target_id: int,
) -> ContentReaction | None:
    return (
        db.query(ContentReaction)
        .filter(
            ContentReaction.user_id == user_id,
            ContentReaction.target_type == target_type,
            ContentReaction.target_id == target_id,
        )
        .first()
    )


def set_reaction(
    db: Session,
    user_id: int,
    target_type: ContentReactionType,
    target_id: int,
    emoji: str,
) -> ContentReaction | None:
    """
    One user — one reaction per target. Clicking the same emoji clears it.
    Clicking a different emoji replaces the previous one.
    """
    existing = my_reaction(db, user_id, target_type, target_id)
    if existing:
        if existing.emoji == emoji:
            db.delete(existing)
            db.commit()
            return None
        existing.emoji = emoji
        db.commit()
        db.refresh(existing)
        return existing

    r = ContentReaction(
        user_id=user_id,
        target_id=target_id,
        target_type=target_type,
        emoji=emoji,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


def aggregate(rows: list[tuple[ContentReaction, User]]) -> dict[str, int]:
    return dict(Counter(r.emoji for r, _ in rows))
