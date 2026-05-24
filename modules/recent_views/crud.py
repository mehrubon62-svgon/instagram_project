from datetime import datetime, timezone

from sqlalchemy.orm import Session, selectinload

from models import RecentView, Post, PostHashtag


def track(db: Session, user_id: int, post_id: int) -> None:
    existing = (
        db.query(RecentView)
        .filter(RecentView.user_id == user_id, RecentView.post_id == post_id)
        .first()
    )
    if existing:
        existing.viewed_at = datetime.now(timezone.utc)
    else:
        db.add(RecentView(user_id=user_id, post_id=post_id))
    db.commit()


def list_recent(db: Session, user_id: int, limit: int = 30, offset: int = 0):
    q = (
        db.query(Post)
        .join(RecentView, RecentView.post_id == Post.id)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .filter(RecentView.user_id == user_id, Post.is_archived.is_(False))
        .order_by(RecentView.viewed_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def clear_recent(db: Session, user_id: int) -> int:
    rows = db.query(RecentView).filter(RecentView.user_id == user_id).delete()
    db.commit()
    return rows
