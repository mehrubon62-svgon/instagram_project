from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User, NotificationType
from dependencies import get_current_user
from modules.posts.crud import get_post
from modules.comments.schemas import CommentCreate, CommentOut, CommentList
from modules.comments.crud import (
    create_comment,
    get_comment,
    list_post_comments,
    list_replies,
    delete_comment,
    count_comment_likes,
    count_replies,
    is_comment_liked,
)
from modules.notifications.crud import create_notification
from modules.websockets.events import push_notification_for, push_post_commented
from modules.mentions.crud import process_mentions


# Действия над одним комментом
router = APIRouter(prefix="/comments", tags=["Comments"])

# Вложенный — комментарии конкретного поста
post_comments_router = APIRouter(prefix="/posts/{post_id}/comments", tags=["Comments"])


def _serialize(db: Session, comment, current_user_id: int) -> CommentOut:
    return CommentOut(
        id=comment.id,
        text=comment.text,
        parent_id=comment.parent_id,
        author=comment.author,
        created_at=comment.created_at,
        likes_count=count_comment_likes(db, comment.id),
        replies_count=count_replies(db, comment.id),
        is_liked=is_comment_liked(db, current_user_id, comment.id),
    )


@post_comments_router.post("", response_model=CommentOut, status_code=201)
async def add_comment(
    post_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.comments_disabled:
        raise HTTPException(status_code=403, detail="Comments are disabled for this post")

    if data.parent_id is not None:
        parent = get_comment(db, data.parent_id)
        if not parent or parent.post_id != post_id:
            raise HTTPException(status_code=400, detail="Invalid parent comment")

    comment = create_comment(
        db,
        user_id=current_user.id,
        post_id=post_id,
        text=data.text,
        parent_id=data.parent_id,
    )

    process_mentions(db, data.text, "comment", comment.id, current_user.id)

    out = _serialize(db, comment, current_user.id)

    if post.user_id != current_user.id:
        notif = create_notification(
            db,
            recipient_id=post.user_id,
            actor_id=current_user.id,
            type=NotificationType.comment,
            target_id=post.id,
            target_type="post",
        )
        await push_notification_for(db, notif)
        await push_post_commented(post.user_id, post.id, out.model_dump(mode="json"))

    return out


@post_comments_router.get("", response_model=CommentList)
def list_for_post(
    post_id: int,
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    items, total = list_post_comments(db, post_id, limit, offset)
    return CommentList(
        items=[_serialize(db, c, current_user.id) for c in items],
        total=total,
    )


@router.get("/{comment_id}/replies", response_model=CommentList)
def list_comment_replies(
    comment_id: int,
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    parent = get_comment(db, comment_id)
    if not parent:
        raise HTTPException(status_code=404, detail="Comment not found")
    items, total = list_replies(db, comment_id, limit, offset)
    return CommentList(
        items=[_serialize(db, c, current_user.id) for c in items],
        total=total,
    )


@router.delete("/{comment_id}")
def remove_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comment = get_comment(db, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    post = get_post(db, comment.post_id) if comment.post_id else None
    is_owner = comment.user_id == current_user.id
    is_post_author = post and post.user_id == current_user.id
    if not (is_owner or is_post_author or current_user.role.value == "admin"):
        raise HTTPException(status_code=403, detail="Cannot delete this comment")

    delete_comment(db, comment)
    return {"detail": "Comment deleted"}


@router.put("/{comment_id}", response_model=CommentOut)
def edit_comment(
    comment_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from modules.comments.crud import update_comment_text

    comment = get_comment(db, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your comment")
    update_comment_text(db, comment, data.text)
    return _serialize(db, comment, current_user.id)



# Reel comments router
reel_comments_router = APIRouter(prefix="/reels/{reel_id}/comments", tags=["Comments"])


@reel_comments_router.post("", response_model=CommentOut, status_code=201)
async def add_reel_comment(
    reel_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from modules.reels.crud import get_reel
    from modules.comments.crud import create_reel_comment

    reel = get_reel(db, reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")

    if data.parent_id is not None:
        parent = get_comment(db, data.parent_id)
        if not parent or parent.reel_id != reel_id:
            raise HTTPException(status_code=400, detail="Invalid parent comment")

    comment = create_reel_comment(
        db,
        user_id=current_user.id,
        reel_id=reel_id,
        text=data.text,
        parent_id=data.parent_id,
    )

    process_mentions(db, data.text, "comment", comment.id, current_user.id)

    if reel.user_id != current_user.id:
        notif = create_notification(
            db,
            recipient_id=reel.user_id,
            actor_id=current_user.id,
            type=NotificationType.comment,
            target_id=reel.id,
            target_type="reel",
        )
        await push_notification_for(db, notif)

    return _serialize(db, comment, current_user.id)


@reel_comments_router.get("", response_model=CommentList)
def list_for_reel(
    reel_id: int,
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from modules.reels.crud import get_reel
    from modules.comments.crud import list_reel_comments

    reel = get_reel(db, reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    items, total = list_reel_comments(db, reel_id, limit, offset)
    return CommentList(
        items=[_serialize(db, c, current_user.id) for c in items],
        total=total,
    )
