from sqlalchemy.orm import Session

from models import Block, Follow, User


def block_user(db: Session, blocker_id: int, blocked_id: int) -> bool:
    """Returns True if a new block was created, False if it already existed."""
    existing = (
        db.query(Block)
        .filter(Block.blocker_id == blocker_id, Block.blocked_id == blocked_id)
        .first()
    )
    if existing:
        return False
    db.add(Block(blocker_id=blocker_id, blocked_id=blocked_id))
    # Remove follow relationships in both directions
    db.query(Follow).filter(
        ((Follow.follower_id == blocker_id) & (Follow.following_id == blocked_id))
        | ((Follow.follower_id == blocked_id) & (Follow.following_id == blocker_id))
    ).delete(synchronize_session=False)
    db.commit()
    return True


def unblock_user(db: Session, blocker_id: int, blocked_id: int) -> bool:
    block = (
        db.query(Block)
        .filter(Block.blocker_id == blocker_id, Block.blocked_id == blocked_id)
        .first()
    )
    if not block:
        return False
    db.delete(block)
    db.commit()
    return True


def is_blocked(db: Session, blocker_id: int, blocked_id: int) -> bool:
    return (
        db.query(Block)
        .filter(Block.blocker_id == blocker_id, Block.blocked_id == blocked_id)
        .first()
        is not None
    )


def is_either_blocking(db: Session, user_a: int, user_b: int) -> bool:
    return (
        db.query(Block)
        .filter(
            ((Block.blocker_id == user_a) & (Block.blocked_id == user_b))
            | ((Block.blocker_id == user_b) & (Block.blocked_id == user_a))
        )
        .first()
        is not None
    )


def list_blocked(db: Session, user_id: int, limit: int = 50, offset: int = 0):
    q = (
        db.query(User)
        .join(Block, Block.blocked_id == User.id)
        .filter(Block.blocker_id == user_id)
        .order_by(Block.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total
