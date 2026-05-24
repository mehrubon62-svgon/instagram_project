from sqlalchemy.orm import Session, selectinload

from models import PhotoTag, Media, User


def add_tag(
    db: Session, media_id: int, user_id: int, x: int | None, y: int | None
) -> PhotoTag:
    existing = (
        db.query(PhotoTag)
        .filter(PhotoTag.media_id == media_id, PhotoTag.user_id == user_id)
        .first()
    )
    if existing:
        if x is not None:
            existing.x = x
        if y is not None:
            existing.y = y
        db.commit()
        return existing
    tag = PhotoTag(media_id=media_id, user_id=user_id, x=x, y=y)
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return tag


def remove_tag(db: Session, tag_id: int) -> bool:
    tag = db.query(PhotoTag).filter(PhotoTag.id == tag_id).first()
    if not tag:
        return False
    db.delete(tag)
    db.commit()
    return True


def list_media_tags(db: Session, media_id: int):
    rows = (
        db.query(PhotoTag, User)
        .join(User, User.id == PhotoTag.user_id)
        .filter(PhotoTag.media_id == media_id)
        .all()
    )
    return rows


def get_media(db: Session, media_id: int) -> Media | None:
    return db.query(Media).filter(Media.id == media_id).first()
