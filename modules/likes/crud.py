from sqlalchemy.orm import Session

from models import Like, TargetType, User
from modules.ml.cache import profile_cache, user_vector_cache


def toggle_like(
    db: Session, user_id: int, target_id: int, target_type: TargetType
) -> tuple[bool, int]:
    """
    Returns (is_liked_after, total_count).
    Creates a like if absent, otherwise removes it.
    """
    from models import Post  # imported lazily to avoid circular imports

    existing = (
        db.query(Like)
        .filter(
            Like.user_id == user_id,
            Like.target_id == target_id,
            Like.target_type == target_type,
        )
        .first()
    )
    if existing:
        db.delete(existing)
        is_liked = False
    else:
        db.add(Like(user_id=user_id, target_id=target_id, target_type=target_type))
        is_liked = True

    # Denormalized counter on the post
    if target_type == TargetType.post:
        post = db.query(Post).filter(Post.id == target_id).first()
        if post is not None:
            post.likes_count = max(0, (post.likes_count or 0) + (1 if is_liked else -1))

    db.commit()

    # Invalidate the recommendation caches — the profile has changed
    profile_cache.invalidate(user_id)
    user_vector_cache.invalidate(user_id)

    if target_type == TargetType.post:
        post = db.query(Post).filter(Post.id == target_id).first()
        total = post.likes_count if post else 0
    else:
        total = (
            db.query(Like)
            .filter(Like.target_id == target_id, Like.target_type == target_type)
            .count()
        )
    return is_liked, total


def list_users_who_liked(
    db: Session,
    target_id: int,
    target_type: TargetType,
    limit: int = 50,
    offset: int = 0,
):
    q = (
        db.query(User)
        .join(Like, Like.user_id == User.id)
        .filter(Like.target_id == target_id, Like.target_type == target_type)
        .order_by(Like.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total
