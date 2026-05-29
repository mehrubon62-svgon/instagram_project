from sqlalchemy.orm import Session

from models import Follow, FollowStatus, User


def follow_user(db: Session, follower_id: int, target: User) -> tuple[Follow, bool]:
    """Returns (follow, created). If a row already exists, returns it unchanged."""
    existing = (
        db.query(Follow)
        .filter(Follow.follower_id == follower_id, Follow.following_id == target.id)
        .first()
    )
    if existing:
        return existing, False

    status = FollowStatus.pending if target.is_private else FollowStatus.accepted
    follow = Follow(
        follower_id=follower_id,
        following_id=target.id,
        status=status,
    )
    db.add(follow)
    db.commit()
    db.refresh(follow)
    return follow, True


def unfollow_user(db: Session, follower_id: int, following_id: int) -> bool:
    follow = (
        db.query(Follow)
        .filter(Follow.follower_id == follower_id, Follow.following_id == following_id)
        .first()
    )
    if not follow:
        return False
    db.delete(follow)
    db.commit()
    return True


def list_followers(db: Session, user_id: int, limit: int = 50, offset: int = 0):
    q = (
        db.query(User)
        .join(Follow, Follow.follower_id == User.id)
        .filter(
            Follow.following_id == user_id,
            Follow.status == FollowStatus.accepted,
        )
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def list_following(db: Session, user_id: int, limit: int = 50, offset: int = 0):
    q = (
        db.query(User)
        .join(Follow, Follow.following_id == User.id)
        .filter(
            Follow.follower_id == user_id,
            Follow.status == FollowStatus.accepted,
        )
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def list_follow_requests(db: Session, user_id: int) -> list[Follow]:
    return (
        db.query(Follow)
        .filter(
            Follow.following_id == user_id,
            Follow.status == FollowStatus.pending,
        )
        .all()
    )


def get_follow_by_id(db: Session, follow_id: int) -> Follow | None:
    return db.query(Follow).filter(Follow.id == follow_id).first()


def accept_follow(db: Session, follow: Follow) -> Follow:
    follow.status = FollowStatus.accepted
    db.commit()
    db.refresh(follow)
    return follow


def reject_follow(db: Session, follow: Follow) -> None:
    db.delete(follow)
    db.commit()
