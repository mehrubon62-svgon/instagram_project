from sqlalchemy.orm import Session, selectinload

from models import Collection, Save, Post, PostHashtag
from modules.ml.cache import profile_cache, user_vector_cache


def create_collection(
    db: Session, user_id: int, name: str, cover_url: str | None = None
) -> Collection:
    coll = Collection(user_id=user_id, name=name, cover_url=cover_url)
    db.add(coll)
    db.commit()
    db.refresh(coll)
    return coll


def get_collection(db: Session, coll_id: int) -> Collection | None:
    return db.query(Collection).filter(Collection.id == coll_id).first()


def list_user_collections(db: Session, user_id: int) -> list[Collection]:
    return (
        db.query(Collection)
        .filter(Collection.user_id == user_id)
        .order_by(Collection.created_at.desc())
        .all()
    )


def update_collection(
    db: Session, coll: Collection, name: str | None = None, cover_url: str | None = None
) -> Collection:
    if name is not None:
        coll.name = name
    if cover_url is not None:
        coll.cover_url = cover_url
    db.commit()
    db.refresh(coll)
    return coll


def delete_collection(db: Session, coll: Collection) -> None:
    db.delete(coll)
    db.commit()


def count_collection_saves(db: Session, coll_id: int) -> int:
    return db.query(Save).filter(Save.collection_id == coll_id).count()


def toggle_save(
    db: Session, user_id: int, post_id: int, collection_id: int | None = None
) -> bool:
    """Returns True if the post was added to saves; False if it was removed."""
    existing = (
        db.query(Save)
        .filter(Save.user_id == user_id, Save.post_id == post_id)
        .first()
    )
    post = db.query(Post).filter(Post.id == post_id).first()

    if existing:
        db.delete(existing)
        if post is not None:
            post.saves_count = max(0, (post.saves_count or 0) - 1)
        db.commit()
        profile_cache.invalidate(user_id)
        user_vector_cache.invalidate(user_id)
        return False

    db.add(Save(user_id=user_id, post_id=post_id, collection_id=collection_id))
    if post is not None:
        post.saves_count = (post.saves_count or 0) + 1
    db.commit()
    profile_cache.invalidate(user_id)
    user_vector_cache.invalidate(user_id)
    return True


def is_saved(db: Session, user_id: int, post_id: int) -> bool:
    return (
        db.query(Save)
        .filter(Save.user_id == user_id, Save.post_id == post_id)
        .first()
        is not None
    )


def get_save(db: Session, user_id: int, post_id: int) -> Save | None:
    return (
        db.query(Save)
        .filter(Save.user_id == user_id, Save.post_id == post_id)
        .first()
    )


def move_save(db: Session, save: Save, collection_id: int | None) -> Save:
    save.collection_id = collection_id
    db.commit()
    db.refresh(save)
    return save


def list_saved_posts(
    db: Session, user_id: int, collection_id: int | None = None, limit: int = 20, offset: int = 0
):
    q = (
        db.query(Post)
        .join(Save, Save.post_id == Post.id)
        .options(
            selectinload(Post.author),
            selectinload(Post.media),
            selectinload(Post.hashtags).selectinload(PostHashtag.hashtag),
        )
        .filter(Save.user_id == user_id)
        .order_by(Save.created_at.desc())
    )
    if collection_id is not None:
        q = q.filter(Save.collection_id == collection_id)
    total = q.count()
    items = q.offset(offset).limit(limit).all()
    return items, total
