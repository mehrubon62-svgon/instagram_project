from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from models import get_db, User, Post, PostHashtag
from dependencies import get_current_user
from modules.posts.crud import get_post
from modules.posts.schemas import PostList
from modules.posts.router import _serialize_post


router = APIRouter(prefix="/archive", tags=["Archive"])


@router.post("/posts/{post_id}")
def archive_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")
    post.is_archived = True
    db.commit()
    return {"detail": "Archived"}


@router.delete("/posts/{post_id}")
def unarchive_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = get_post(db, post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Post not found")
    post.is_archived = False
    db.commit()
    return {"detail": "Unarchived"}


@router.get("/posts", response_model=PostList)
def my_archived(
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = (
        db.query(Post)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .filter(Post.user_id == current_user.id, Post.is_archived.is_(True))
        .order_by(Post.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=total,
    )
