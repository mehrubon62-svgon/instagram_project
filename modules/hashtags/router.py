from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User
from dependencies import get_current_user
from modules.hashtags.schemas import HashtagOut
from modules.hashtags.crud import (
    search_hashtags,
    get_hashtag_by_name,
    list_posts_by_hashtag,
    count_hashtag_posts,
)
from modules.posts.schemas import PostList
from modules.posts.router import _serialize_post


router = APIRouter(prefix="/hashtags", tags=["Hashtags"])


@router.get("/search", response_model=list[HashtagOut])
def search(
    q: str = Query(..., min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return search_hashtags(db, q)


@router.get("/{name}", response_model=HashtagOut)
def get_tag(
    name: str,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    tag = get_hashtag_by_name(db, name)
    if not tag:
        raise HTTPException(status_code=404, detail="Hashtag not found")
    return HashtagOut(
        id=tag.id,
        name=tag.name,
        posts_count=count_hashtag_posts(db, tag.id),
    )


@router.get("/{name}/posts", response_model=PostList)
def posts_by_hashtag(
    name: str,
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tag = get_hashtag_by_name(db, name)
    if not tag:
        raise HTTPException(status_code=404, detail="Hashtag not found")
    items, total = list_posts_by_hashtag(db, tag.id, limit, offset)
    # Скрываем посты приватных аккаунтов, на которые не подписан
    visible = []
    from modules.users.crud import get_follow
    from models import FollowStatus

    for p in items:
        if p.user_id == current_user.id or not p.author.is_private:
            visible.append(p)
            continue
        f = get_follow(db, current_user.id, p.user_id)
        if f and f.status == FollowStatus.accepted:
            visible.append(p)

    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in visible],
        total=len(visible),
    )
