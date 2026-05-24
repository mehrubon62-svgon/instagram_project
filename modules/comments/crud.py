from sqlalchemy.orm import Session, selectinload

from models import Comment, Like, TargetType


def create_comment(
    db: Session,
    user_id: int,
    post_id: int,
    text: str,
    parent_id: int | None = None,
) -> Comment:
    from models import Post

    comment = Comment(
        post_id=post_id,
        user_id=user_id,
        text=text,
        parent_id=parent_id,
    )
    db.add(comment)
    post = db.query(Post).filter(Post.id == post_id).first()
    if post is not None:
        post.comments_count = (post.comments_count or 0) + 1
    db.commit()
    db.refresh(comment)
    return comment


def get_comment(db: Session, comment_id: int) -> Comment | None:
    return (
        db.query(Comment)
        .options(selectinload(Comment.author))
        .filter(Comment.id == comment_id)
        .first()
    )


def list_post_comments(db: Session, post_id: int, limit: int = 50, offset: int = 0):
    q = (
        db.query(Comment)
        .options(selectinload(Comment.author))
        .filter(Comment.post_id == post_id, Comment.parent_id.is_(None))
        .order_by(Comment.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def list_replies(db: Session, comment_id: int, limit: int = 50, offset: int = 0):
    q = (
        db.query(Comment)
        .options(selectinload(Comment.author))
        .filter(Comment.parent_id == comment_id)
        .order_by(Comment.created_at.asc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def delete_comment(db: Session, comment: Comment) -> None:
    from models import Post

    post = db.query(Post).filter(Post.id == comment.post_id).first()
    if post is not None:
        post.comments_count = max(0, (post.comments_count or 0) - 1)
    db.delete(comment)
    db.commit()


def count_comment_likes(db: Session, comment_id: int) -> int:
    return (
        db.query(Like)
        .filter(Like.target_type == TargetType.comment, Like.target_id == comment_id)
        .count()
    )


def count_replies(db: Session, comment_id: int) -> int:
    return db.query(Comment).filter(Comment.parent_id == comment_id).count()


def is_comment_liked(db: Session, user_id: int, comment_id: int) -> bool:
    return (
        db.query(Like)
        .filter(
            Like.user_id == user_id,
            Like.target_type == TargetType.comment,
            Like.target_id == comment_id,
        )
        .first()
        is not None
    )



# ===== Reel comments =====

def create_reel_comment(
    db: Session,
    user_id: int,
    reel_id: int,
    text: str,
    parent_id: int | None = None,
) -> Comment:
    from models import Reel

    c = Comment(
        reel_id=reel_id,
        user_id=user_id,
        text=text,
        parent_id=parent_id,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


def list_reel_comments(db: Session, reel_id: int, limit: int = 50, offset: int = 0):
    q = (
        db.query(Comment)
        .options(selectinload(Comment.author))
        .filter(Comment.reel_id == reel_id, Comment.parent_id.is_(None))
        .order_by(Comment.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total



def update_comment_text(db: Session, comment: Comment, new_text: str) -> Comment:
    comment.text = new_text
    db.commit()
    db.refresh(comment)
    return comment
