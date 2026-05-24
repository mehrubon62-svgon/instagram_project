from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User
from dependencies import get_current_user
from modules.users.crud import get_user_by_id
from modules.blocks.schemas import BlockResponse, BlockedUsersList
from modules.blocks.crud import block_user, unblock_user, list_blocked


router = APIRouter(prefix="/blocks", tags=["Blocks"])


@router.post("/{user_id}", response_model=BlockResponse)
def block(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot block yourself")
    target = get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    created = block_user(db, current_user.id, user_id)
    return BlockResponse(detail="Blocked" if created else "Already blocked", is_blocked=True)


@router.delete("/{user_id}", response_model=BlockResponse)
def unblock(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not unblock_user(db, current_user.id, user_id):
        raise HTTPException(status_code=404, detail="User is not blocked")
    return BlockResponse(detail="Unblocked", is_blocked=False)


@router.get("", response_model=BlockedUsersList)
def my_blocks(
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = list_blocked(db, current_user.id, limit, offset)
    return BlockedUsersList(items=items, total=total)
