from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from models import get_db, User
from dependencies import get_current_user
from modules.feed.crud import get_feed, get_explore
from modules.posts.schemas import PostList
from modules.posts.router import _serialize_post


router = APIRouter(prefix="/feed", tags=["Feed"])


@router.get("", response_model=PostList)
def feed(
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = get_feed(db, current_user.id, limit, offset)
    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=total,
    )


@router.get("/explore", response_model=PostList)
def explore(
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = get_explore(db, current_user.id, limit, offset)
    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=total,
    )
