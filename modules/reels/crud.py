from sqlalchemy.orm import Session, selectinload

from models import Reel, Audio, Like, TargetType


def create_audio(
    db: Session, title: str, artist: str | None, url: str, duration: int | None, user_id: int
) -> Audio:
    audio = Audio(
        title=title, artist=artist, url=url, duration=duration, original_user_id=user_id
    )
    db.add(audio)
    db.commit()
    db.refresh(audio)
    return audio


def get_audio(db: Session, audio_id: int) -> Audio | None:
    return db.query(Audio).filter(Audio.id == audio_id).first()


def list_audios(db: Session, limit: int = 50, offset: int = 0):
    q = db.query(Audio).order_by(Audio.created_at.desc())
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def create_reel(
    db: Session,
    user_id: int,
    video_url: str,
    cover_url: str | None,
    caption: str | None,
    audio_id: int | None,
    duration: int | None,
) -> Reel:
    reel = Reel(
        user_id=user_id,
        video_url=video_url,
        cover_url=cover_url,
        caption=caption,
        audio_id=audio_id,
        duration=duration,
    )
    db.add(reel)
    db.commit()
    db.refresh(reel)
    return reel


def get_reel(db: Session, reel_id: int) -> Reel | None:
    return (
        db.query(Reel)
        .options(selectinload(Reel.user), selectinload(Reel.audio))
        .filter(Reel.id == reel_id)
        .first()
    )


def list_reels(db: Session, limit: int = 20, offset: int = 0):
    q = (
        db.query(Reel)
        .options(selectinload(Reel.user), selectinload(Reel.audio))
        .filter(Reel.is_archived.is_(False))
        .order_by(Reel.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def list_user_reels(db: Session, user_id: int, limit: int = 20, offset: int = 0):
    q = (
        db.query(Reel)
        .options(selectinload(Reel.user), selectinload(Reel.audio))
        .filter(Reel.user_id == user_id, Reel.is_archived.is_(False))
        .order_by(Reel.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def list_reels_by_audio(db: Session, audio_id: int, limit: int = 20, offset: int = 0):
    q = (
        db.query(Reel)
        .options(selectinload(Reel.user), selectinload(Reel.audio))
        .filter(Reel.audio_id == audio_id, Reel.is_archived.is_(False))
        .order_by(Reel.created_at.desc())
    )
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total


def increment_views(db: Session, reel: Reel) -> None:
    reel.views_count = (reel.views_count or 0) + 1
    db.commit()


def delete_reel(db: Session, reel: Reel) -> None:
    db.delete(reel)
    db.commit()
