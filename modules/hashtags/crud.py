from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from models import Hashtag, Post, PostHashtag


def search_hashtags(db: Session, query: str, limit: int = 20):
    q = query.lower().lstrip("#")
    rows = (
        db.query(
            Hashtag,
            func.count(PostHashtag.id).label("posts_count"),
        )
        .outerjoin(PostHashtag, PostHashtag.hashtag_id == Hashtag.id)
        .filter(Hashtag.name.ilike(f"%{q}%"))
        .group_by(Hashtag.id)
        .order_by(func.count(PostHashtag.id).desc())
        .limit(limit)
        .all()
    )
    return [
        {"id": h.id, "name": h.name, "posts_count": count}
        for h, count in rows
    ]


def get_hashtag_by_name(db: Session, name: str) -> Hashtag | None:
    return db.query(Hashtag).filter(Hashtag.name == name.lower().lstrip("#")).first()


def list_posts_by_hashtag(
    db: Session, hashtag_id: int, limit: int = 20, offset: int = 0
):
    q = (
        db.query(Post)
        .join(PostHashtag, PostHashtag.post_id == Post.id)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .filter(
            PostHashtag.hashtag_id == hashtag_id,
            Post.is_archived.is_(False),
        )
        .order_by(Post.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def count_hashtag_posts(db: Session, hashtag_id: int) -> int:
    return (
        db.query(PostHashtag).filter(PostHashtag.hashtag_id == hashtag_id).count()
    )
