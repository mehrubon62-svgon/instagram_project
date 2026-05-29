from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User, NotificationType
from dependencies import get_current_user
from modules.users.crud import get_user_by_id
from modules.follows.schemas import FollowResponse, FollowList, FollowRequestItem
from modules.follows.crud import (
    follow_user,
    unfollow_user,
    list_followers,
    list_following,
    list_follow_requests,
    get_follow_by_id,
    accept_follow,
    reject_follow,
)
from modules.notifications.crud import create_notification
from modules.websockets.events import (
    push_notification_for,
    push_new_follower,
    push_follow_accepted,
)


router = APIRouter(prefix="/follows", tags=["Follows"])

# /users/{user_id}/followers, /users/{user_id}/following
user_follows_router = APIRouter(prefix="/users/{user_id}", tags=["Follows"])


def _user_brief(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "full_name": u.full_name,
        "avatar_url": u.avatar_url,
    }


@router.post("/{user_id}", response_model=FollowResponse)
async def follow(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot follow yourself")

    target = get_user_by_id(db, user_id)
    if not target or not target.is_active:
        raise HTTPException(status_code=404, detail="User not found")

    follow_obj, created = follow_user(db, current_user.id, target)
    if created:
        notif = create_notification(
            db,
            recipient_id=target.id,
            actor_id=current_user.id,
            type=(
                NotificationType.follow_request
                if follow_obj.status.value == "pending"
                else NotificationType.follow
            ),
            target_id=current_user.id,
            target_type="user",
        )
        await push_notification_for(db, notif)
        await push_new_follower(
            target.id, _user_brief(current_user), follow_obj.status.value
        )

    return FollowResponse(
        detail="Followed" if created else "Already following",
        status=follow_obj.status.value,
    )


@router.delete("/{user_id}")
def unfollow(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not unfollow_user(db, current_user.id, user_id):
        raise HTTPException(status_code=404, detail="Not following this user")
    return {"detail": "Unfollowed"}


@user_follows_router.get("/followers", response_model=FollowList)
def followers(
    user_id: int,
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    target = get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    items, total = list_followers(db, user_id, limit, offset)
    return FollowList(items=items, total=total)


@user_follows_router.get("/following", response_model=FollowList)
def following(
    user_id: int,
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    target = get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    items, total = list_following(db, user_id, limit, offset)
    return FollowList(items=items, total=total)


@router.get("/me/requests", response_model=list[FollowRequestItem])
def my_follow_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    follows = list_follow_requests(db, current_user.id)
    return [FollowRequestItem(follow_id=f.id, user=f.follower) for f in follows]


@router.post("/requests/{follow_id}/accept")
async def accept_request(
    follow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    follow_obj = get_follow_by_id(db, follow_id)
    if not follow_obj or follow_obj.following_id != current_user.id:
        raise HTTPException(status_code=404, detail="Follow request not found")
    accept_follow(db, follow_obj)
    notif = create_notification(
        db,
        recipient_id=follow_obj.follower_id,
        actor_id=current_user.id,
        type=NotificationType.follow,
        target_id=current_user.id,
        target_type="user",
    )
    await push_notification_for(db, notif)
    await push_follow_accepted(follow_obj.follower_id, _user_brief(current_user))
    return {"detail": "Follow request accepted"}


@router.post("/requests/{follow_id}/reject")
def reject_request(
    follow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    follow_obj = get_follow_by_id(db, follow_id)
    if not follow_obj or follow_obj.following_id != current_user.id:
        raise HTTPException(status_code=404, detail="Follow request not found")
    reject_follow(db, follow_obj)
    return {"detail": "Follow request rejected"}



@router.get("/me/mutual", response_model=FollowList)
def mutual_followers(
    limit: int = Query(200, le=500),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Users with mutual accepted follow — candidates for a group chat."""
    from sqlalchemy.orm import aliased
    from models import Follow as _F, FollowStatus as _FS

    f1 = aliased(_F)  # I follow them
    f2 = aliased(_F)  # they follow me

    q = (
        db.query(User)
        .join(f1, f1.following_id == User.id)
        .join(f2, f2.follower_id == User.id)
        .filter(
            f1.follower_id == current_user.id,
            f1.status == _FS.accepted,
            f2.following_id == current_user.id,
            f2.status == _FS.accepted,
            User.is_active.is_(True),
        )
        .order_by(User.username.asc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return FollowList(items=items, total=total)
