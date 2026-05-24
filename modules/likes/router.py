from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User, TargetType, NotificationType
from dependencies import get_current_user
from modules.posts.crud import get_post
from modules.comments.crud import get_comment
from modules.likes.schemas import LikeResponse, LikeUserList
from modules.likes.crud import toggle_like, list_users_who_liked
from modules.notifications.crud import create_notification
from modules.websockets.events import push_notification_for, push_post_liked


# /posts/{post_id}/like, /posts/{post_id}/likes
post_likes_router = APIRouter(prefix="/posts/{post_id}", tags=["Likes"])

# /comments/{comment_id}/like
comment_likes_router = APIRouter(prefix="/comments/{comment_id}", tags=["Likes"])


@post_likes_router.post("/like", response_model=LikeResponse)
async def like_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    is_liked, total = toggle_like(db, current_user.id, post_id, TargetType.post)
    if is_liked and post.user_id != current_user.id:
        notif = create_notification(
            db,
            recipient_id=post.user_id,
            actor_id=current_user.id,
            type=NotificationType.like,
            target_id=post.id,
            target_type="post",
        )
        await push_notification_for(db, notif)
        await push_post_liked(post.user_id, post.id, current_user.id, total)

    return LikeResponse(
        detail="Liked" if is_liked else "Unliked",
        likes_count=total,
        is_liked=is_liked,
    )


@post_likes_router.get("/likes", response_model=LikeUserList)
def post_likers(
    post_id: int,
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    items, total = list_users_who_liked(db, post_id, TargetType.post, limit, offset)
    return LikeUserList(items=items, total=total)


@comment_likes_router.post("/like", response_model=LikeResponse)
async def like_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comment = get_comment(db, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    is_liked, total = toggle_like(db, current_user.id, comment_id, TargetType.comment)
    if is_liked and comment.user_id != current_user.id:
        notif = create_notification(
            db,
            recipient_id=comment.user_id,
            actor_id=current_user.id,
            type=NotificationType.like,
            target_id=comment.id,
            target_type="comment",
        )
        await push_notification_for(db, notif)

    return LikeResponse(
        detail="Liked" if is_liked else "Unliked",
        likes_count=total,
        is_liked=is_liked,
    )
