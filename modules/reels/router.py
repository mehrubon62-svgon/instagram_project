from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import get_db, User, TargetType, NotificationType, Like
from dependencies import get_current_user
from modules.users.crud import get_user_by_id
from modules.reels.schemas import (
    AudioCreate,
    AudioOut,
    ReelCreate,
    ReelOut,
    ReelList,
)
from modules.reels.crud import (
    create_audio,
    get_audio,
    list_audios,
    create_reel,
    get_reel,
    list_reels,
    list_user_reels,
    list_reels_by_audio,
    increment_views,
    delete_reel,
)
from modules.likes.crud import toggle_like
from modules.notifications.crud import create_notification
from modules.websockets.events import push_notification_for


router = APIRouter(prefix="/reels", tags=["Reels"])

# /users/{user_id}/reels
user_reels_router = APIRouter(prefix="/users/{user_id}", tags=["Reels"])


def _serialize_audio(a) -> AudioOut | None:
    return AudioOut.model_validate(a) if a else None


def _likes_count_reel(db: Session, reel_id: int) -> int:
    return (
        db.query(Like)
        .filter(Like.target_type == TargetType.post, Like.target_id == reel_id)
        .count()
    )


def _is_liked_reel(db: Session, user_id: int, reel_id: int) -> bool:
    return (
        db.query(Like)
        .filter(
            Like.user_id == user_id,
            Like.target_type == TargetType.post,
            Like.target_id == reel_id,
        )
        .first()
        is not None
    )


def _serialize(db: Session, reel, current_user_id: int) -> ReelOut:
    return ReelOut(
        id=reel.id,
        user=reel.user,
        video_url=reel.video_url,
        cover_url=reel.cover_url,
        caption=reel.caption,
        audio=_serialize_audio(reel.audio),
        duration=reel.duration,
        views_count=reel.views_count,
        likes_count=_likes_count_reel(db, reel.id),
        comments_count=0,
        is_liked=_is_liked_reel(db, current_user_id, reel.id),
        created_at=reel.created_at,
    )


# ---- Audios ----

@router.post("/audios", response_model=AudioOut, status_code=201)
def add_audio(
    data: AudioCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    audio = create_audio(
        db, data.title, data.artist, data.url, data.duration, current_user.id
    )
    return audio


@router.get("/audios", response_model=list[AudioOut])
def all_audios(
    limit: int = Query(50, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    items, _ = list_audios(db, limit, offset)
    return items


@router.get("/audios/{audio_id}", response_model=AudioOut)
def get_audio_endpoint(
    audio_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    audio = get_audio(db, audio_id)
    if not audio:
        raise HTTPException(status_code=404, detail="Audio not found")
    return audio


@router.get("/audios/{audio_id}/reels", response_model=ReelList)
def reels_by_audio(
    audio_id: int,
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = list_reels_by_audio(db, audio_id, limit, offset)
    return ReelList(items=[_serialize(db, r, current_user.id) for r in items], total=total)


# ---- Reels ----

@router.post("", response_model=ReelOut, status_code=201)
def create(
    data: ReelCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if data.audio_id is not None and not get_audio(db, data.audio_id):
        raise HTTPException(status_code=400, detail="Audio not found")
    reel = create_reel(
        db,
        user_id=current_user.id,
        video_url=data.video_url,
        cover_url=data.cover_url,
        caption=data.caption,
        audio_id=data.audio_id,
        duration=data.duration,
    )
    reel = get_reel(db, reel.id)
    return _serialize(db, reel, current_user.id)


@router.get("", response_model=ReelList)
def explore(
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = list_reels(db, limit, offset)
    return ReelList(items=[_serialize(db, r, current_user.id) for r in items], total=total)


@user_reels_router.get("/reels", response_model=ReelList)
def by_user(
    user_id: int,
    limit: int = Query(20, le=50),
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    items, total = list_user_reels(db, user.id, limit, offset)
    return ReelList(items=[_serialize(db, r, current_user.id) for r in items], total=total)


@router.get("/{reel_id}", response_model=ReelOut)
def retrieve(
    reel_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reel = get_reel(db, reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    return _serialize(db, reel, current_user.id)


@router.post("/{reel_id}/view")
def view(
    reel_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reel = get_reel(db, reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    increment_views(db, reel)
    return {"detail": "Counted", "views_count": reel.views_count}


@router.post("/{reel_id}/like")
async def like(
    reel_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reel = get_reel(db, reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    is_liked, total = toggle_like(db, current_user.id, reel_id, TargetType.post)
    if is_liked and reel.user_id != current_user.id:
        notif = create_notification(
            db,
            recipient_id=reel.user_id,
            actor_id=current_user.id,
            type=NotificationType.reel_like,
            target_id=reel.id,
            target_type="reel",
        )
        await push_notification_for(db, notif)
    return {"detail": "Liked" if is_liked else "Unliked", "likes_count": total, "is_liked": is_liked}


@router.delete("/{reel_id}")
def remove(
    reel_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reel = get_reel(db, reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    if reel.user_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not your reel")
    delete_reel(db, reel)
    return {"detail": "Reel deleted"}
