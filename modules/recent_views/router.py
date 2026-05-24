from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from models import get_db, User
from dependencies import get_current_user
from modules.recent_views.crud import list_recent, clear_recent
from modules.posts.schemas import PostList
from modules.posts.router import _serialize_post


router = APIRouter(prefix="/recent-views", tags=["RecentViews"])


@router.get("", response_model=PostList)
def my_recent(
    limit: int = Query(30, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = list_recent(db, current_user.id, limit, offset)
    return PostList(
        items=[_serialize_post(db, p, current_user.id) for p in items],
        total=total,
    )


@router.delete("")
def clear_my_recent(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    n = clear_recent(db, current_user.id)
    return {"detail": "Cleared", "removed": n}
