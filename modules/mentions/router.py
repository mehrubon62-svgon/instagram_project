from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from models import get_db, User
from dependencies import get_current_user
from modules.mentions.crud import list_mentions_of_user


router = APIRouter(prefix="/mentions", tags=["Mentions"])


class MentionItem(BaseModel):
    id: int
    source_type: str
    source_id: int
    created_at: str


class MentionList(BaseModel):
    items: list[MentionItem]
    total: int


@router.get("/me", response_model=MentionList)
def my_mentions(
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = list_mentions_of_user(db, current_user.id, limit, offset)
    return MentionList(
        items=[
            MentionItem(
                id=m.id,
                source_type=m.source_type,
                source_id=m.source_id,
                created_at=m.created_at.isoformat(),
            )
            for m in items
        ],
        total=total,
    )
