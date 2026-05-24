from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from models import get_db, User, NotificationType
from dependencies import get_current_user
from modules.users.crud import get_user_by_id
from modules.posts.crud import get_post
from modules.photo_tags.schemas import PhotoTagCreate, PhotoTagOut
from modules.photo_tags.crud import add_tag, remove_tag, list_media_tags, get_media
from modules.notifications.crud import create_notification
from modules.websockets.events import push_notification_for


router = APIRouter(prefix="/photo-tags", tags=["PhotoTags"])


@router.post("/media/{media_id}", response_model=PhotoTagOut, status_code=201)
async def tag_user(
    media_id: int,
    data: PhotoTagCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    media = get_media(db, media_id)
    if not media:
        raise HTTPException(status_code=404, detail="Media not found")
    post = get_post(db, media.post_id)
    if not post or post.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only post author can tag")

    target = get_user_by_id(db, data.user_id)
    if not target or not target.is_active:
        raise HTTPException(status_code=404, detail="User not found")

    tag = add_tag(db, media_id, data.user_id, data.x, data.y)

    if data.user_id != current_user.id:
        notif = create_notification(
            db,
            recipient_id=data.user_id,
            actor_id=current_user.id,
            type=NotificationType.tag,
            target_id=post.id,
            target_type="post",
        )
        await push_notification_for(db, notif)

    return PhotoTagOut(
        id=tag.id,
        media_id=tag.media_id,
        user=target,
        x=tag.x,
        y=tag.y,
    )


@router.get("/media/{media_id}", response_model=list[PhotoTagOut])
def media_tags(
    media_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    rows = list_media_tags(db, media_id)
    return [
        PhotoTagOut(id=t.id, media_id=t.media_id, user=u, x=t.x, y=t.y)
        for t, u in rows
    ]


@router.delete("/{tag_id}")
def untag(
    tag_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not remove_tag(db, tag_id):
        raise HTTPException(status_code=404, detail="Tag not found")
    return {"detail": "Removed"}
