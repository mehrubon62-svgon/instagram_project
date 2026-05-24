from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from models import get_db, User, CloseFriend
from dependencies import get_current_user
from modules.users.crud import get_user_by_id
from modules.users.schemas import UserPublic


router = APIRouter(prefix="/close-friends", tags=["CloseFriends"])


@router.get("", response_model=list[UserPublic])
def my_close_friends(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(User)
        .join(CloseFriend, CloseFriend.friend_id == User.id)
        .filter(CloseFriend.owner_id == current_user.id)
        .all()
    )
    return rows


@router.post("/{user_id}")
def add_close_friend(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot add yourself")
    target = get_user_by_id(db, user_id)
    if not target or not target.is_active:
        raise HTTPException(status_code=404, detail="User not found")
    existing = (
        db.query(CloseFriend)
        .filter(CloseFriend.owner_id == current_user.id, CloseFriend.friend_id == user_id)
        .first()
    )
    if existing:
        return {"detail": "Already in close friends"}
    db.add(CloseFriend(owner_id=current_user.id, friend_id=user_id))
    db.commit()
    return {"detail": "Added to close friends"}


@router.delete("/{user_id}")
def remove_close_friend(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cf = (
        db.query(CloseFriend)
        .filter(CloseFriend.owner_id == current_user.id, CloseFriend.friend_id == user_id)
        .first()
    )
    if not cf:
        raise HTTPException(status_code=404, detail="Not in close friends")
    db.delete(cf)
    db.commit()
    return {"detail": "Removed"}
