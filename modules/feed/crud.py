from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from models import Post, Follow, FollowStatus, PostHashtag, User


def _following_ids_select(user_id: int):
    return select(Follow.following_id).where(
        Follow.follower_id == user_id,
        Follow.status == FollowStatus.accepted,
    )


def get_feed(db: Session, user_id: int, limit: int = 20, offset: int = 0):
    """Feed: posts from the user and from people they follow (accepted)."""
    following_ids = _following_ids_select(user_id)

    q = (
        db.query(Post)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .filter(Post.is_archived.is_(False), Post.is_draft.is_(False))
        .filter(
            (Post.user_id == user_id) | (Post.user_id.in_(following_ids))
        )
        .order_by(Post.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def get_explore(db: Session, user_id: int, limit: int = 20, offset: int = 0):
    """Explore: fresh posts from public accounts, excluding your own and accounts you already follow."""
    following_ids = _following_ids_select(user_id)

    q = (
        db.query(Post)
        .join(User, User.id == Post.user_id)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .filter(
            Post.is_archived.is_(False),
            Post.is_draft.is_(False),
            User.is_private.is_(False),
            User.is_active.is_(True),
            Post.user_id != user_id,
            ~Post.user_id.in_(following_ids),
        )
        .order_by(Post.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total
