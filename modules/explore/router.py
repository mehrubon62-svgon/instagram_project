from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from models import get_db, User
from dependencies import get_current_user
from modules.users.schemas import UserPublic
from modules.users.crud import search_users
from modules.hashtags.schemas import HashtagOut
from modules.hashtags.crud import search_hashtags
from modules.posts.schemas import PostList
from modules.posts.router import _serialize_post
from modules.posts.crud import HASHTAG_RE  # для безопасного fallback
from sqlalchemy.orm import selectinload
from models import Post, PostHashtag


router = APIRouter(prefix="/explore", tags=["Explore"])


class GlobalSearchResult(BaseModel):
    users: list[UserPublic]
    hashtags: list[HashtagOut]


@router.get("/search", response_model=GlobalSearchResult)
def global_search(
    q: str = Query(..., min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    users = search_users(db, q, limit=10)
    tags = search_hashtags(db, q, limit=10)
    return GlobalSearchResult(users=users, hashtags=tags)


@router.get("/posts", response_model=PostList)
def trending_posts(
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Тренды: публичные посты, сортированные по числу лайков (упрощённо — по дате)."""
    q = (
        db.query(Post)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .filter(Post.is_archived.is_(False))
        .order_by(Post.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=total,
    )
